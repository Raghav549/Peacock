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

usage: elfrun.py [--trace FILE] [--mem] [--div] [--window] [--stdin FILE]
                 [--checkpoints FILE] [--dump START COUNT FILE]
                 [--scan PATTERNS OUT [--scan-exit]] ELF [ARGS...]

  --trace FILE  write "blocks <n> <sha256>" (and with --mem, "mem <n> <sha256>")
  --mem         also hash every data read/write address and size
  --div         also hash the operands of every executed division instruction
                (the one instruction class the compiler emits whose duration
                depends on its operand values); writes "div <n> <sha256>
                unhooked <k>".  Needs the `capstone` package.
  --window      trace only between the first and second getrandom system
                calls (the probe brackets the secret operation with
                प्रक्रिया.यादृच्छिकाष्टकाः(१))

  --checkpoints FILE   write the running block hash every 65,536 blocks, to
                       locate where two runs first diverge
  --dump START COUNT FILE   write the addresses of blocks START..START+COUNT
  --scan PATTERNS OUT  at the first getrandom system call (with --scan-exit:
                       when the program exits instead), search every mapped
                       byte of the process (image, heap, both stacks) and the
                       general registers for each pattern in PATTERNS (lines
                       "NAME HEX") and write "NAME HITS" lines to OUT.  Used
                       by tools/evidence/wipe_scan.sh to look for key residue.

Requires the `unicorn` Python package.
"""
import hashlib
import os
import struct
import sys

from unicorn import (Uc, UC_ARCH_ARM64, UC_ARCH_X86, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_INTR,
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
    def __init__(self, path, argv, trace_mem=False, window=False, stdin_path=None, trace_div=False):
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
        self.trace_div = trace_div
        self.div_hash = hashlib.sha256()
        self.div_count = 0
        self.div_sites = {}
        self.div_unhooked = 0
        self.div_blocks = {}
        self.scan = None
        self.scan_exit = False
        self.scan_result = None
        self.checkpoints = None
        self.dump = None
        self.dumped = []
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
        if trace_div:
            self.hook_divisions()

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

    # ---- residue scan
    def scan_memory(self):
        image = []
        for begin, end, _prot in self.uc.mem_regions():
            image.append(bytes(self.uc.mem_read(begin, end - begin + 1)))
        if self.aarch64:
            registers = [self.uc.reg_read(A.UC_ARM64_REG_X0 + i) for i in range(29)]
            registers += [self.uc.reg_read(A.UC_ARM64_REG_X29), self.uc.reg_read(A.UC_ARM64_REG_X30)]
        else:
            registers = [self.uc.reg_read(getattr(X, "UC_X86_REG_" + name)) for name in
                         ("RAX", "RBX", "RCX", "RDX", "RSI", "RDI", "RBP", "R8", "R9", "R10", "R11",
                          "R12", "R13", "R14", "R15")]
        image.append(b"".join(struct.pack("<Q", value) for value in registers))
        self.scan_result = []
        self.scan_bytes = sum(len(part) for part in image)
        for name, pattern in self.scan:
            hits = 0
            for part in image:
                at = part.find(pattern)
                while at >= 0:
                    hits += 1
                    at = part.find(pattern, at + 1)
            self.scan_result.append((name, hits))

    # ---- division census
    def hook_divisions(self):
        """Find every division instruction in the executable segments and hook it.

        AArch64 instructions are four bytes, so every word is tested.  On x86-64
        each byte position that can start a DIV/IDIV is decoded with capstone.
        A position that is not really an instruction start never executes, so a
        false candidate is harmless; a missed one is caught in on_block, which
        decodes every executed block and counts divisions that have no hook.
        """
        import capstone
        if self.aarch64:
            self.cs = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
        else:
            self.cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
            self.cs.detail = True
        d = self.data
        phoff = struct.unpack_from("<Q", d, 32)[0]
        phentsize, phnum = struct.unpack_from("<HH", d, 54)
        for i in range(phnum):
            ptype, flags, off, vaddr, _pa, filesz, _memsz = struct.unpack_from("<IIQQQQQ", d, phoff + i * phentsize)
            if ptype != 1 or not flags & 1:
                continue
            code = d[off:off + filesz]
            if self.aarch64:
                for pos in range(0, len(code) - 3, 4):
                    word = struct.unpack_from("<I", code, pos)[0]
                    if word & 0x7FE0F800 == 0x1AC00800:
                        self.div_sites[vaddr + pos] = ((word >> 5) & 31, (word >> 16) & 31)
            else:
                for pos in range(len(code) - 1):
                    if code[pos] not in (0xF6, 0xF7) or (code[pos + 1] >> 3) & 7 not in (6, 7):
                        continue
                    for start in (pos, pos - 1, pos - 2):
                        if start < 0:
                            continue
                        found = next(self.cs.disasm(code[start:start + 15], vaddr + start, 1), None)
                        if found is not None and found.mnemonic in ("div", "idiv") and start + found.size > pos:
                            self.div_sites[vaddr + start] = self.x86_divisor(found)
        for address in self.div_sites:
            self.uc.hook_add(UC_HOOK_CODE, self.on_division, None, address, address)

    def x86_divisor(self, insn):
        operand = insn.operands[0]
        if operand.type == 1:  # register
            return getattr(X, "UC_X86_REG_" + insn.reg_name(operand.reg).upper())
        return None

    def on_division(self, uc, address, _size, _user):
        if not self.tracing:
            return
        site = self.div_sites[address]
        if self.aarch64:
            values = [0 if r == 31 else uc.reg_read(A.UC_ARM64_REG_X0 + r) if r < 29 else
                      uc.reg_read(A.UC_ARM64_REG_X29 if r == 29 else A.UC_ARM64_REG_X30) for r in site]
        else:
            values = [uc.reg_read(X.UC_X86_REG_RAX), uc.reg_read(X.UC_X86_REG_RDX),
                      uc.reg_read(site) if site is not None else 0]
            if site is None:
                self.div_unhooked += 1
        self.div_hash.update(struct.pack("<Q", address))
        for value in values:
            self.div_hash.update(struct.pack("<Q", value & 0xFFFFFFFFFFFFFFFF))
        self.div_count += 1

    def check_block_divisions(self, uc, address, size):
        missing = self.div_blocks.get(address)
        if missing is None:
            missing = 0
            for insn in self.cs.disasm(bytes(uc.mem_read(address, size)), address):
                if insn.mnemonic in ("div", "idiv", "sdiv", "udiv") and insn.address not in self.div_sites:
                    missing += 1
            self.div_blocks[address] = missing
        self.div_unhooked += missing

    # ---- tracing
    def on_block(self, uc, address, size, _user):
        if self.tracing:
            if self.trace_div:
                self.check_block_divisions(uc, address, size)
            self.block_hash.update(struct.pack("<QI", address, size))
            self.block_count += 1
            if self.checkpoints is not None and not self.block_count & 0xFFFF:
                self.checkpoints.append(self.block_hash.hexdigest()[:16])
            if self.dump is not None and self.dump[0] <= self.block_count < self.dump[0] + self.dump[1]:
                self.dumped.append(address)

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
                 131: "sigaltstack", 8: "lseek", 87: "unlink", 4: "stat", 6: "lstat", 262: "newfstatat",
                 102: "getuid", 107: "geteuid"}
    NAMES_A64 = {63: "read", 64: "write", 56: "openat", 57: "close", 80: "fstat", 222: "mmap", 226: "mprotect",
                 215: "munmap", 214: "brk", 93: "exit", 94: "exit_group", 278: "getrandom", 173: "getppid",
                 172: "getpid", 113: "clock_gettime", 134: "rt_sigaction", 135: "rt_sigprocmask",
                 132: "sigaltstack", 62: "lseek", 35: "unlinkat", 79: "newfstatat", 174: "getuid", 175: "geteuid"}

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
            if self.scan is not None and self.scan_result is None:
                self.scan_memory()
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
            if self.scan is not None and self.scan_result is None and not self.scan_exit:
                self.scan_memory()
            if self.window:
                self.markers += 1
                self.tracing = self.markers == 1
            self.ret(a1)
        elif name in ("getuid", "geteuid"):
            self.ret(os.geteuid())
        elif name == "getppid":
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
    div = False
    window = False
    stdin_path = None
    checkpoints = None
    dump = None
    scan = None
    scan_exit = False
    while argv and argv[0].startswith("--"):
        flag = argv.pop(0)
        if flag == "--trace":
            trace = argv.pop(0)
        elif flag == "--mem":
            mem = True
        elif flag == "--div":
            div = True
        elif flag == "--window":
            window = True
        elif flag == "--stdin":
            stdin_path = argv.pop(0)
        elif flag == "--checkpoints":
            checkpoints = argv.pop(0)
        elif flag == "--scan":
            scan = (argv.pop(0), argv.pop(0))
        elif flag == "--scan-exit":
            scan_exit = True
        elif flag == "--dump":
            dump = (int(argv.pop(0)), int(argv.pop(0)), argv.pop(0))
        else:
            raise SystemExit(__doc__)
    if not argv:
        raise SystemExit(__doc__)
    machine = Machine(argv[0], argv, trace_mem=mem, window=window, stdin_path=stdin_path, trace_div=div)
    if checkpoints:
        machine.checkpoints = []
    if dump:
        machine.dump = dump[:2]
    if scan:
        with open(scan[0], encoding="ascii") as handle:
            machine.scan = [(line.split()[0], bytes.fromhex(line.split()[1])) for line in handle if line.strip()]
        machine.scan_exit = scan_exit
    code = machine.run()
    if checkpoints:
        with open(checkpoints, "w", encoding="utf-8") as handle:
            handle.write("\n".join(machine.checkpoints) + "\n")
    if dump:
        with open(dump[2], "w", encoding="utf-8") as handle:
            handle.write("\n".join("%x" % address for address in machine.dumped) + "\n")
    if scan:
        if machine.scan_result is None:
            raise SystemExit("elfrun: --scan given but the program never reached the scan point")
        with open(scan[1], "w", encoding="utf-8") as handle:
            handle.write("scanned %d bytes\n" % machine.scan_bytes)
            for name, hits in machine.scan_result:
                handle.write("%s %d\n" % (name, hits))
    if trace:
        with open(trace, "w", encoding="utf-8") as handle:
            handle.write("blocks %d %s\n" % (machine.block_count, machine.block_hash.hexdigest()))
            if mem:
                handle.write("mem %d %s\n" % (machine.mem_count, machine.mem_hash.hexdigest()))
            if div:
                handle.write("div %d %s unhooked %d\n" % (machine.div_count, machine.div_hash.hexdigest(),
                                                          machine.div_unhooked))
    sys.exit(code)


if __name__ == "__main__":
    main()
