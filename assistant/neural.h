/* Single-stream integer-weight transformer inference, 2 blocks, 4 heads.
 * Each position attends only to its own and earlier cached keys/values. */
#include <math.h>
#include "weights.inc"
enum { WIDTH=64, WINDOW=64, HEAD=16 };
typedef struct { const signed char *q; float scale; } Weight;
#define W(i) {w##i, S##i}
#ifdef PEACOCK_FIT
static float features[WIDTH];
#define OUTPUT W(20)
#else
#include "head.inc"
#define OUTPUT {adapted, ADAPTED_SCALE}
#endif
static const Weight params[] = {
    W(0),W(1),W(2),W(3),W(4),W(5),W(6),W(7),W(8),W(9),
    W(10),W(11),W(12),W(13),W(14),W(15),W(16),W(17),W(18),W(19),OUTPUT
};
#undef W
static void normalize(const float *x, float *out, int offset) {
    float mean=0, var=0;
    Weight gain=params[offset], bias=params[offset+1];
    for(int j=0;j<WIDTH;j++) mean+=x[j]/WIDTH;
    for(int j=0;j<WIDTH;j++) var+=(x[j]-mean)*(x[j]-mean)/WIDTH;
    float r=1/sqrtf(var+1e-5f);
    for(int j=0;j<WIDTH;j++)
        out[j]=(x[j]-mean)*r*gain.q[j]*gain.scale + bias.q[j]*bias.scale;
}
static void project(int index,const float *x,float *out,int rows,int cols) {
    Weight w=params[index];
    for(int i=0;i<rows;i++) {
        float dot=0;
        for(int j=0;j<cols;j++) dot+=w.q[i*cols+j]*x[j];
        out[i]=dot*w.scale;
    }
}
static int advance(int token,int pos) {
    static float cache[2][WINDOW][3*WIDTH];
    float x[WIDTH], norm[WIDTH], heads[WIDTH], hidden[2*WIDTH], logits[VOCAB];
    for(int j=0;j<WIDTH;j++)
        x[j]=S0*w0[token*WIDTH+j]+S1*w1[pos*WIDTH+j];
    for(int l=0;l<2;l++) {
        int b=2+8*l;
        normalize(x,norm,b);
        project(b+2,norm,cache[l][pos],3*WIDTH,WIDTH);
        for(int h=0;h<WIDTH;h+=HEAD) {
            float scores[WINDOW], maximum=-INFINITY, total=0;
            for(int k=0;k<=pos;k++) {
                float dot=0;
                for(int j=h;j<h+HEAD;j++)
                    dot+=cache[l][pos][j]*cache[l][k][WIDTH+j];
                scores[k]=dot*0.25f;
                if(scores[k]>maximum) maximum=scores[k];
            }
            for(int k=0;k<=pos;k++) total+=(scores[k]=expf(scores[k]-maximum));
            for(int j=h;j<h+HEAD;j++) {
                float sum=0;
                for(int k=0;k<=pos;k++) sum+=scores[k]*cache[l][k][2*WIDTH+j];
                heads[j]=sum/total;
            }
        }
        project(b+3,heads,norm,WIDTH,WIDTH);
        for(int j=0;j<WIDTH;j++) x[j]+=norm[j];
        normalize(x,norm,b+4);
        project(b+6,norm,hidden,2*WIDTH,WIDTH);
        for(int j=0;j<2*WIDTH;j++) if(hidden[j]<0) hidden[j]=0;
        project(b+7,hidden,norm,WIDTH,2*WIDTH);
        for(int j=0;j<WIDTH;j++) x[j]+=norm[j];
    }
    normalize(x,norm,18);
#ifdef PEACOCK_FIT
    memcpy(features,norm,sizeof features);
#endif
    project(20,norm,logits,VOCAB,WIDTH);
    int best=0;
    for(int j=1;j<VOCAB;j++) if(logits[j]>logits[best]) best=j;
    return best;
}
static int encode_scalar(unsigned c,char *dst) {
    if(c<128) { *dst=(char)c; return 1; }
    int n=c<2048?2:c<65536?3:4;
    for(int j=n-1;j>0;j--) { dst[j]=(char)(128|(c&63)); c>>=6; }
    dst[0]=(char)((n==2?192:n==3?224:240)|c);
    return n;
}
static int generate(const char *prefix,char *line) {
    int pos=0,next=advance(1,0),len=0;
    while(*prefix) {
        int k=2,n=0;
        char bytes[4];
        for(;k<VOCAB;k++) {
            n=encode_scalar(vocab[k],bytes);
            if(!strncmp(prefix,bytes,n)) break;
        }
        if(k==VOCAB || ++pos>=WINDOW-1) return 0;
        memcpy(line+len,prefix,n);
        prefix+=n;
        len+=n;
        next=advance(k,pos);
    }
    int initial=len;
    while(pos<WINDOW-1 && next>=2 && vocab[next]>=32) {
        len+=encode_scalar(vocab[next],line+len);
        next=advance(next,++pos);
    }
    line[len]=0;
    return len>initial;
}
