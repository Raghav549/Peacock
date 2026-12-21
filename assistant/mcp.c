/* Standalone, sequential JSON-RPC over stdio. No shells or program execution. */
#define PEACOCK_MCP 1
#define main compiler_host_main
#include "../bootstrap/seed.c"
#undef main
#include "assist.c"
#include "json/cJSON.h"

static int discard(const char *data,size_t length,void *context) {
    (void)data; (void)length; (void)context;
    return 0;
}
static const char *check_program(const char *s) {
    size_t n=strlen(s);
    if(n>INPUT_LIMIT) return "Source exceeds 256 KiB";
    memcpy(input,s,n);
    input_size=n;
    p_error_target_active=1;
    if(setjmp(p_error_target)) {
        p_error_target_active=0;
        p_runtime_cleanup();
        return p_last_error();
    }
    size_t pos=0;
    while(pos<n) decode(input,n,&pos);
    const char *error=NULL;
    peacock_run(20000000,discard,NULL,&error);
    p_error_target_active=0;
    return error;
}

static cJSON *field(cJSON *obj,const char *name) {
    return cJSON_GetObjectItemCaseSensitive(obj,name);
}
static const char *str(cJSON *obj,const char *key) {
    const char *v=cJSON_GetStringValue(field(obj,key));
    return v?v:"";
}
static void failure(cJSON *reply,int code,const char *message) {
    cJSON *e=cJSON_AddObjectToObject(reply,"error");
    cJSON_AddNumberToObject(e,"code",code);
    cJSON_AddStringToObject(e,"message",message);
}
static void describe(cJSON *tools,const char *name,const char *description) {
    cJSON *t=cJSON_CreateObject();
    cJSON_AddItemToArray(tools,t);
    cJSON_AddStringToObject(t,"name",name);
    cJSON_AddStringToObject(t,"description",description);
    cJSON *schema=cJSON_AddObjectToObject(t,"inputSchema");
    cJSON_AddStringToObject(schema,"type","object");
    cJSON *props=cJSON_AddObjectToObject(schema,"properties");
    cJSON_AddStringToObject(cJSON_AddObjectToObject(props,"source"),"type","string");
    cJSON_AddItemToArray(cJSON_AddArrayToObject(schema,"required"),cJSON_CreateString("source"));
}
static void call_tool(cJSON *reply,cJSON *args) {
    const char *name=str(args,"name");
    const char *s=cJSON_GetStringValue(field(field(args,"arguments"),"source"));
    if(!s || strlen(s)>INPUT_LIMIT) {
        failure(reply,-32602,"Expected UTF-8 source up to 256 KiB");
        return;
    }
    strcpy(source,s);
    written=0;
    answer[0]=0;
    const char *error=NULL,*result=answer;
    if(!strcmp(name,"suggest")) predict(source);
    else if(!strcmp(name,"neural")) neural_line(source);
    else if(!strcmp(name,"fix")) {
        repair(source);
        error=check_program(answer);
    } else if(!strcmp(name,"check")) {
        error=check_program(s);
        result="Accepted by the native PEACOCK compiler";
    } else {
        failure(reply,-32602,"Unknown tool");
        return;
    }
    cJSON *res=cJSON_AddObjectToObject(reply,"result");
    if(error) cJSON_AddBoolToObject(res,"isError",1);
    cJSON *item=cJSON_CreateObject();
    cJSON_AddItemToArray(cJSON_AddArrayToObject(res,"content"),item);
    cJSON_AddStringToObject(item,"type","text");
    cJSON_AddStringToObject(item,"text",error?error:result);
}
static void dispatch(cJSON *req) {
    cJSON *id=field(req,"id");
    const char *method=str(req,"method");
    int valid=!strcmp(str(req,"jsonrpc"),"2.0") && *method;
    if(valid && !id) return;
    cJSON *reply=cJSON_CreateObject();
    cJSON_AddStringToObject(reply,"jsonrpc","2.0");
    cJSON_AddItemToObject(reply,"id",id?cJSON_Duplicate(id,1):cJSON_CreateNull());
    if(!req) failure(reply,-32700,"Parse error");
    else if(!valid) failure(reply,-32600,"Invalid request");
    else if(!strcmp(method,"initialize")) {
        cJSON *res=cJSON_AddObjectToObject(reply,"result");
        cJSON_AddStringToObject(res,"protocolVersion","2025-06-18");
        cJSON_AddObjectToObject(cJSON_AddObjectToObject(res,"capabilities"),"tools");
        cJSON *info=cJSON_AddObjectToObject(res,"serverInfo");
        cJSON_AddStringToObject(info,"name","peacock");
        cJSON_AddStringToObject(info,"version","0.12.0");
    } else if(!strcmp(method,"ping")) cJSON_AddObjectToObject(reply,"result");
    else if(!strcmp(method,"tools/list")) {
        cJSON *tools=cJSON_AddArrayToObject(cJSON_AddObjectToObject(reply,"result"),"tools");
        describe(tools,"check","Compile native-subset source without executing it.");
        describe(tools,"fix","Preview compiler-checked semicolon repairs.");
        describe(tools,"suggest","Suggest lines from source through the cursor.");
        describe(tools,"neural","Generate an unchecked line with the local transformer.");
    } else if(!strcmp(method,"tools/call")) call_tool(reply,field(req,"params"));
    else failure(reply,-32601,"Method not found");
    char *json=cJSON_PrintUnformatted(reply);
    if(json) { puts(json); fflush(stdout); cJSON_free(json); }
    cJSON_Delete(reply);
}
int main(void) {
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
#endif
    static char line[2*1024*1024];
    while(fgets(line,sizeof line,stdin)) {
        if(!strchr(line,'\n') && !feof(stdin)) {
            int c;
            while((c=getchar())!=EOF && c!='\n') {}
            dispatch(NULL);
            continue;
        }
        /* cJSON strings use NUL termination. Reject embedded NUL escapes. */
        cJSON *request=strstr(line,"\\u0000")?NULL:cJSON_ParseWithOpts(line,NULL,1);
        dispatch(request);
        cJSON_Delete(request);
    }
    return ferror(stdin)?1:0;
}
