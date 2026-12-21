/* Fine-tune only the output projection of the frozen character transformer.
 * Input files contain one training example per line. Validation files follow --.
 * Measure the actual quantized output that ships, on the same tokens as the base. */
#include <stdio.h>
#include <string.h>
#define PEACOCK_FIT
#include "neural.h"

static float head[VOCAB][WIDTH];
static signed char quant[VOCAB*WIDTH];
static double loss[2];
static long correct[2], tokens;

static void step(int token, int pos, int target, int train) {
    int base = advance(token,pos);
    float logits[VOCAB], sum=0;
    int best=0;
    for (int i=0;i<VOCAB;i++) {
        float x=0;
        for (int j=0;j<WIDTH;j++) x+=head[i][j]*features[j];
        logits[i]=x;
        if (x>logits[best]) best=i;
    }
    float max=logits[best], actual=logits[target];
    for (int i=0;i<VOCAB;i++) sum+=(logits[i]=expf(logits[i]-max));
    if (train) {
        for (int i=0;i<VOCAB;i++) {
            float grad=0.0007f*((i==target)-logits[i]/sum);
            for (int j=0;j<WIDTH;j++) head[i][j]+=grad*features[j];
        }
    } else {
        ++tokens;
        correct[0]+=base==target;
        correct[1]+=best==target;
        loss[1]+=log(sum)+max-actual;
        project(20,features,logits,VOCAB,WIDTH);
        sum=0;
        for (int i=0;i<VOCAB;i++) sum+=expf(logits[i]-logits[base]);
        loss[0]+=log(sum)+logits[base]-logits[target];
    }
}

static void line(char *s,int train) {
    s+=strspn(s," \t");
    size_t n=strcspn(s,"\r\n");
    while (n && (s[n-1]==' ' || s[n-1]=='\t')) n--;
    if (!n || *s=='/' || *s=='*') return;
    s[n++]='\n';
    s[n]=0;
    int ids[WINDOW+1]={1}, length=0;
    while (*s && length<WINDOW) {
        int k=2,m=0;
        for (;k<VOCAB;k++) {
            char bytes[4];
            m=encode_scalar(vocab[k],bytes);
            if (!strncmp(bytes,s,m)) break;
        }
        if (k==VOCAB) return;
        ids[++length]=k;
        s+=m;
    }
    if (length>5)
        for (int i=0;i<length;i++) step(ids[i],i,ids[i+1],train);
}

int main(int argc,char **argv) {
    int train=1;
    for (int i=0;i<VOCAB*WIDTH;i++) head[i/WIDTH][i%WIDTH]=w20[i]*S20;
    for (int a=1;a<argc;a++) {
        if (!strcmp(argv[a],"--")) {
            if (!train || a==1) return 2;
            train=0;
            for (int i=0;i<VOCAB*WIDTH;i++) {
                float *x=&head[i/WIDTH][i%WIDTH];
                quant[i]=(signed char)roundf(fmaxf(-127,fminf(127,*x/S20)));
                *x=quant[i]*S20;
            }
            continue;
        }
        FILE *file=fopen(argv[a],"rb");
        if (!file) { perror(argv[a]); return 1; }
        char buf[8194];
        while (fgets(buf,sizeof buf-1,file)) {
            if (!strchr(buf,'\n') && !feof(file)) return 1;
            line(buf,train);
        }
        if (ferror(file) || fclose(file)) return 1;
    }
    if (!tokens) return 2;
    fprintf(stderr,"%ld validation tokens\n",tokens);
    for (int i=0;i<2;i++)
        fprintf(stderr,"%s loss %.5f accuracy %.5f\n",i?"adapted":"base",loss[i]/tokens,(double)correct[i]/tokens);
    puts("#define ADAPTED_SCALE S20\nstatic const signed char adapted[] = {");
    for (int i=0;i<VOCAB*WIDTH;i++) printf("%d,%s",quant[i],(i+1)%32?"":"\n");
    puts("};");
    return ferror(stdout)!=0;
}
