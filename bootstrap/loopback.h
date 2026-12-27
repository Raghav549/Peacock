/* Single-client loopback transport for the native VM. No outbound connections. */
#ifdef _WIN32
typedef SOCKET Endpoint;
#define CLOSED INVALID_SOCKET
#define end_socket closesocket
typedef int AddrSize;
#else
#include <netinet/in.h>
#include <sys/socket.h>
#include <sys/select.h>
#include <signal.h>
typedef int Endpoint;
#define CLOSED (-1)
#define end_socket close
typedef socklen_t AddrSize;
#endif

static int allow_listen;
static Endpoint listener=CLOSED, peer=CLOSED;

static int readable(Endpoint socket_id,int ms) {
    fd_set fds;
#ifndef _WIN32
    if (socket_id>=FD_SETSIZE) p_fail("PE4003","socket limit");
#endif
    FD_ZERO(&fds);
    FD_SET(socket_id,&fds);
    struct timeval timeout={ms/1000,(ms%1000)*1000};
    int n=select((int)socket_id+1,&fds,NULL,NULL,&timeout);
    if (n<0) p_fail("PE4002","socket wait failed");
    return n;
}

static PValue receive_text(int length) {
    char buf[65537];
    int n=0;
    while (length<0 || n<length) {
        if (n>=16384 && length<0) p_fail("PE4003","header limit");
        if (!readable(peer,3000)) p_fail("PE4002","read timeout");
        int got=recv(peer,buf+n,length<0 ? 1 : length-n,0);
        if (got<=0) p_fail("PE4002","short request");
        n+=got;
        if (length<0 && n>=4 && !memcmp(buf+n-4,"\r\n\r\n",4)) break;
    }
    size_t i=0;
    while (i<(size_t)n) if (!decode(buf,n,&i)) p_fail("PE4002","text request required");
    return p_string(buf,n);
}

static PValue loopback(const char *name,int argc,PValue *args) {
    if (!allow_listen) p_fail("PE4002","loopback server requires --listen");
    if (!strcmp(name,"net.listen") && (argc==0 || argc==1) && listener==CLOSED) {
        int listen_port=0;
        if (argc==1) {
            int64_t want=p_require_int(args[0],"port");
            if (want<0 || want>65535) p_fail("PE4002","invalid port");
            listen_port=(int)want;
        }
#ifdef _WIN32
        WSADATA data;
        if (WSAStartup(MAKEWORD(2,2),&data)) p_fail("PE4002","Winsock initialization failed");
#else
        signal(SIGPIPE,SIG_IGN);
#endif
        struct sockaddr_in address={0};
        address.sin_family=AF_INET;
        address.sin_port=htons((uint16_t)listen_port);
        address.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
        AddrSize n=sizeof address;
        listener=socket(AF_INET,SOCK_STREAM,0);
        if (listener==CLOSED) p_fail("PE4002","cannot listen on loopback");
        if (bind(listener,(struct sockaddr *)&address,n) || listen(listener,1) ||
            getsockname(listener,(struct sockaddr *)&address,&n)) {
            char listen_msg[128];
            snprintf(listen_msg,sizeof listen_msg,"cannot listen on loopback (errno %d)",errno);
            p_fail("PE4002",listen_msg);
        }
        return p_int(ntohs(address.sin_port));
    }
    if (!strcmp(name,"net.accept") && argc==1 && listener!=CLOSED && peer==CLOSED) {
        int64_t ms=p_require_int(args[0],"milliseconds");
        if (ms<0 || ms>60000) p_fail("PE4002","invalid timeout");
        fflush(stdout);
        if (!readable(listener,(int)ms)) return p_cstring("");
        peer=accept(listener,NULL,NULL);
        if (peer==CLOSED) p_fail("PE4002","cannot accept");
        return receive_text(-1);
    }
    if (!strcmp(name,"net.read") && argc==1 && peer!=CLOSED) {
        int64_t n=p_require_int(args[0],"byte count");
        if (n<0 || n>65536) p_fail("PE4003","body limit");
        return receive_text((int)n);
    }
    if (!strcmp(name,"net.send") && argc==1 && peer!=CLOSED) {
        PString *s=p_require_string(args[0],"response");
        if (s->length>262144) p_fail("PE4003","response limit");
        for (size_t i=0;i<s->length;) {
            int n=send(peer,s->data+i,(int)(s->length-i),0);
            if (n<=0) p_fail("PE4002","response failed");
            i+=n;
        }
        end_socket(peer);
        peer=CLOSED;
        return p_unit();
    }
    if (!strcmp(name,"net.close") && argc==0 && listener!=CLOSED) {
        if (peer!=CLOSED) end_socket(peer);
        end_socket(listener);
        listener=peer=CLOSED;
#ifdef _WIN32
        WSACleanup();
#endif
        return p_unit();
    }
    p_fail("PE4002","invalid loopback operation");
    return p_unit();
}
