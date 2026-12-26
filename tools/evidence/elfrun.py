#!/usr/bin/env python3
"""Run a static Linux ELF produced by सङ्कलक under the Unicorn CPU emulator.

Evidence tooling only.  Nothing in the build, the runtime or the native test
runner uses this file.  It exists for two measurements that the native tools
cannot make about themselves:

  * executing linux-aarch64 output on an x86-64 host (supplementary to the
    hosted AArch64 runner, never a replacement for it);
  * recording the control-flow trace (and optionally the data-address trace)
    of a run, so two runs that differ only in secret inputs can be compared.
    See tools/evidence/ct_trace.sh.

usage: elfrun.py [--trace FILE] [--mem] [--window] [--stdin FILE] ELF [ARGS...]

  --trace FILE  write "blocks <n> <sha256>" (and with --mem, "mem <n> <sha256>")
  --mem         also hash every data read/write address and size
  --window      trace only between the two marker system calls
                getppid() ... getppid()  (the program brackets the secret
                operation with यन्त्र.आह्वानम्(११०))

Requires the `unicorn` Python package.
"""
import hashlib
import os
import struct
import sys

from unicorn import (Uc, UC_ARCH_ARM64, UC_ARCH_X86, UC_HOOK_BLOCK, UC_HOOK_INSN, UC_HOOK_INTR,
                     UC_HOOK_MEM_READ, UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE, UC_MODE_64, UC_MODE_ARM,
                     UC_PROT_ALL)
from unicorn import arm64_const as A
from unicorn import x86_const as X

PAGE = 0x1000
STACK_TOP = 0x7FFF_F000_0000
STACK_SIZE = 16 << 20
MMAP_BASE = 0x1000_0000_0000


def align_up(v):
    return (v + PAGE - 1) & ~(PAGE - 1)


class Machine:
    def __init__(self, path, argv, trace_mem=False, window=False, stdin_path=None):
        self.data = open(path, "rb").read()
        if self.data[:4] != b"\x7fELF" or self.data[4] != 2:
            raise SystemExit("elfrun: not an ELF64 file")
        self.machine = struct.unpack_from("<H", self.data, 18)[0]
        self.aarch64 = self.machine == 183
        if self.machine not in (62, 183):
            raise SystemExit("elfrun: unsupported machine")
        self.uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM) if self.aarch64 else Uc(UC_ARCH_X86, UC_MODE_64)
        self.mmap_next = MMAP_BASE
        self.brk = 0
        self.exit_code = None
        self.files = {}
        self.next_fd = 3
        self.stdin = open(stdin_path, "rb") if stdin_path else None
        self.window = window
        self.tracing = not window
        self.markers = 0
        self.block_hash = hashlib.sha256()
        self.block_count = 0
        self.mem_hash = hashlib.sha256()
        self.mem_count = 0
        self.unknown = set()
        self.load()
        self.stack(argv)
        self.reserved = []
        self.chunks = set()
        self.uc.hook_add(UC_HOOK_MEM_UNMAPPED, self.on_unmapped)
        self.uc.hook_add(UC_HOOK_BLOCK, self.on_block)
        if trace_mem:
            self.uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self.on_mem)
        if self.aarch64:
            self.uc.reg_write(A.UC_ARM64_REG_CPACR_EL1, 3 << 20)
            self.uc.hook_add(UC_HOOK_INTR, self.on_intr)
        else:
            self.uc.hook_add(UC_HOOK_INSN, self.on_syscall, None, 1, 0, X.UC_X86_INS_SYSCALL)

    # ---- loading
    def load(self):
        d = self.data
        self.entry, phoff = struct.unpack_from("<QQ", d, 24)
        phentsize, phnum = struct.unpack_from("<HH", d, 54)
        top = 0
        for i in range(phnum):
            o = phoff + i * phentsize
            ptype, _flags, off, vaddr, _pa, filesz, memsz = struct.unpack_from("<IIQQQQQ", d, o)
            if ptype != 1:
                continue
            start = vaddr & ~(PAGE - 1)
            end = align_up(vaddr + memsz)
            self.map(start, end - start)
            self.uc.mem_write(vaddr, d[off:off + filesz])
            top = max(top, end)
        self.brk = top
        self.brk_mapped = top

    def map(self, start, size):
        # Tolerate overlap between adjacent segments that share a page.
        addr = start
        while addr < start + size:
            try:
                self.uc.mem_map(addr, PAGE, UC_PROT_ALL)
            except Exception:
                pass
            addr += PAGE

    def stack(self, argv):
        uc = self.uc
        uc.mem_map(STACK_TOP - STACK_SIZE, STACK_SIZE, UC_PROT_ALL)
        sp = STACK_TOP - 0x1000
        pointers = []
        for arg in argv:
            raw = arg.encode("utf-8") + b"\0"
            sp -= len(raw)
            uc.mem_write(sp, raw)
            pointers.append(sp)
        sp -= 16
        uc.mem_write(sp, bytes(range(16)))
        rand = sp
        sp &= ~0xF
        vec = [len(argv)] + pointers + [0] + [0] + [6, PAGE, 25, rand, 0, 0]
        if len(vec) % 2:
            vec.append(0)
        sp -= 8 * len(vec)
        uc.mem_write(sp, struct.pack("<%dQ" % len(vec), *vec))
        uc.reg_write(A.UC_ARM64_REG_SP if self.aarch64 else X.UC_X86_REG_RSP, sp)

    # Large reservations (the runtime reserves its heap up front) are backed
    # lazily, 2 MiB at a time, when first touched.
    CHUNK = 2 << 20

    def on_unmapped(self, uc, access, address, size, value, _user):
        for start, end in self.reserved:
            if start <= address < end:
                chunk = address & ~(self.CHUNK - 1)
                if chunk in self.chunks:
                    return False
                self.chunks.add(chunk)
                uc.mem_map(chunk, self.CHUNK, UC_PROT_ALL)
                return True
        return False

    # ---- tracing
    def on_block(self, uc, address, size, _user):
        if self.tracing:
            self.block_hash.update(struct.pack("<QI", address, size))
            self.block_count += 1

    def on_mem(self, uc, access, address, size, value, _user):
        if self.tracing:
            self.mem_hash.update(struct.pack("<BQI", access & 0xFF, address, size))
            self.mem_count += 1

    # ---- system calls
    def args(self):
        uc = self.uc
        if self.aarch64:
            regs = (A.UC_ARM64_REG_X8, A.UC_ARM64_REG_X0, A.UC_ARM64_REG_X1, A.UC_ARM64_REG_X2,
                    A.UC_ARM64_REG_X3, A.UC_ARM64_REG_X4, A.UC_ARM64_REG_X5)
        else:
            regs = (X.UC_X86_REG_RAX, X.UC_X86_REG_RDI, X.UC_X86_REG_RSI, X.UC_X86_REG_RDX,
                    X.UC_X86_REG_R10, X.UC_X86_REG_R8, X.UC_X86_REG_R9)
        return [uc.reg_read(r) for r in regs]

    def ret(self, value):
        self.uc.reg_write(A.UC_ARM64_REG_X0 if self.aarch64 else X.UC_X86_REG_RAX, value & 0xFFFFFFFFFFFFFFFF)

    def on_intr(self, uc, intno, _user):
        if intno == 2:
            self.dispatch()
        else:
            raise SystemExit("elfrun: unexpected exception %d at %#x" % (intno, uc.reg_read(A.UC_ARM64_REG_PC)))

    def on_syscall(self, uc, _user):
        self.dispatch()

    NAMES_X86 = {0: "read", 1: "write", 2: "open", 3: "close", 5: "fstat", 9: "mmap", 10: "mprotect",
                 11: "munmap", 12: "brk", 60: "exit", 231: "exit_group", 257: "openat", 318: "getrandom",
                 110: "getppid", 39: "getpid", 228: "clock_gettime", 13: "rt_sigaction", 14: "rt_sigprocmask",
                 131: "sigaltstack", 8: "lseek", 87: "unlink", 4: "stat", 6: "lstat", 262: "newfstatat"}
    NAMES_A64 = {63: "read", 64: "write", 56: "openat", 57: "close", 80: "fstat", 222: "mmap", 226: "mprotect",
                 215: "munmap", 214: "brk", 93: "exit", 94: "exit_group", 278: "getrandom", 173: "getppid",
                 172: "getpid", 113: "clock_gettime", 134: "rt_sigaction", 135: "rt_sigprocmask",
                 132: "sigaltstack", 62: "lseek", 35: "unlinkat", 79: "newfstatat"}

    def cstring(self, addr):
        out = bytearray()
        while True:
            b = self.uc.mem_read(addr + len(out), 1)[0]
            if b == 0:
                return out.decode("utf-8", "replace")
            out.append(b)

    def dispatch(self):
        nr, a0, a1, a2, a3, a4, a5 = self.args()
        name = (self.NAMES_A64 if self.aarch64 else self.NAMES_X86).get(nr)
        uc = self.uc
        if name in ("exit", "exit_group"):
            self.exit_code = a0 & 0xFF
            uc.emu_stop()
        elif name == "write":
            data = bytes(uc.mem_read(a1, a2))
            if a0 in (1, 2):
                (sys.stdout if a0 == 1 else sys.stderr).buffer.write(data)
                (sys.stdout if a0 == 1 else sys.stderr).buffer.flush()
                self.ret(a2)
            elif a0 in self.files:
                self.ret(os.write(self.files[a0], data))
            else:
                self.ret(-9)
        elif name == "read":
            if a0 == 0:
                data = self.stdin.read(a2) if self.stdin else b""
            elif a0 in self.files:
                data = os.read(self.files[a0], a2)
            else:
                self.ret(-9)
                return
            uc.mem_write(a1, data)
            self.ret(len(data))
        elif name in ("open", "openat"):
            path = self.cstring(a0 if name == "open" else a1)
            flags = a1 if name == "open" else a2
            if flags & 3:
                self.ret(-13)      # evidence runs never write files
                return
            try:
                fd = os.open(path, os.O_RDONLY)
            except OSError as error:
                self.ret(-error.errno)
                return
            self.files[self.next_fd] = fd
            self.ret(self.next_fd)
            self.next_fd += 1
        elif name == "close":
            if a0 in self.files:
                os.close(self.files.pop(a0))
            self.ret(0)
        elif name == "fstat":
            if a0 not in self.files:
                self.ret(-9)
                return
            st = os.fstat(self.files[a0])
            buf = bytearray(144)
            if self.aarch64:
                struct.pack_into("<QQIIII", buf, 0, st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid)
                struct.pack_into("<q", buf, 48, st.st_size)
            else:
                struct.pack_into("<QQQIII", buf, 0, st.st_dev, st.st_ino, st.st_nlink, st.st_mode, st.st_uid, st.st_gid)
                struct.pack_into("<q", buf, 48, st.st_size)
            uc.mem_write(a1, bytes(buf))
            self.ret(0)
        elif name == "lseek":
            self.ret(os.lseek(self.files[a0], a1, a2) if a0 in self.files else -9)
        elif name == "mmap":
            size = (a1 + self.CHUNK - 1) & ~(self.CHUNK - 1)
            addr = self.mmap_next
            self.mmap_next += size + self.CHUNK
            self.reserved.append((addr, addr + size))
            self.ret(addr)
        elif name in ("munmap", "mprotect", "rt_sigaction", "rt_sigprocmask", "sigaltstack"):
            self.ret(0)
        elif name == "brk":
            if a0 > self.brk_mapped:
                new_top = align_up(a0)
                uc.mem_map(self.brk_mapped, new_top - self.brk_mapped, UC_PROT_ALL)
                self.brk_mapped = new_top
            if a0:
                self.brk = max(self.brk, a0) if a0 >= self.brk else a0
            self.ret(self.brk)
        elif name == "getrandom":
            # Deterministic on purpose: evidence runs must be reproducible.
            uc.mem_write(a0, bytes((7 * i + 1) & 0xFF for i in range(a1)))
            self.ret(a1)
        elif name == "getppid":
            if self.window:
                self.markers += 1
                self.tracing = self.markers == 1
            self.ret(1)
        elif name == "getpid":
            self.ret(2)
        elif name == "clock_gettime":
            uc.mem_write(a1, struct.pack("<QQ", 0, 0))
            self.ret(0)
        elif nr in ((179, 29) if self.aarch64 else (99, 16)):
            self.ret(-25 if nr in (29, 16) else -38)      # ioctl (not a terminal), sysinfo
        else:
            if nr not in self.unknown:
                self.unknown.add(nr)
                sys.stderr.write("elfrun: unsupported system call %d\n" % nr)
            self.ret(-38)

    def run(self):
        try:
            self.uc.emu_start(self.entry, 0)
        except Exception as error:
            pc = self.uc.reg_read(A.UC_ARM64_REG_PC if self.aarch64 else X.UC_X86_REG_RIP)
            raise SystemExit("elfrun: %s at pc=%#x" % (error, pc))
        return 0 if self.exit_code is None else self.exit_code


def main():
    argv = sys.argv[1:]
    trace = None
    mem = False
    window = False
    stdin_path = None
    while argv and argv[0].startswith("--"):
        flag = argv.pop(0)
        if flag == "--trace":
            trace = argv.pop(0)
        elif flag == "--mem":
            mem = True
        elif flag == "--window":
            window = True
        elif flag == "--stdin":
            stdin_path = argv.pop(0)
        else:
            raise SystemExit(__doc__)
    if not argv:
        raise SystemExit(__doc__)
    machine = Machine(argv[0], argv, trace_mem=mem, window=window, stdin_path=stdin_path)
    code = machine.run()
    if trace:
        with open(trace, "w", encoding="utf-8") as handle:
            handle.write("blocks %d %s\n" % (machine.block_count, machine.block_hash.hexdigest()))
            if mem:
                handle.write("mem %d %s\n" % (machine.mem_count, machine.mem_hash.hexdigest()))
    sys.exit(code)


if __name__ == "__main__":
    main()
