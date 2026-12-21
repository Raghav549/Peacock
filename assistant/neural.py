"""Train the small PEACOCK character decoder. PyTorch is only needed to refit."""
import math
import subprocess
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F

root = Path(__file__).resolve().parents[1]
torch.manual_seed(539)
torch.set_num_threads(4)
files = subprocess.check_output(['git','ls-files','-z','*.सूत्र'],cwd=root).decode().split('\0')
docs = [(root/f).read_text(encoding='utf8') for f in files if f and '/invalid/' not in f]
alphabet = ['\0','\1'] + sorted(set(''.join(docs)))
ids = {s:i for i,s in enumerate(alphabet)}
v = len(ids)
d = 64
t = 64
print(len(docs),v,sum(map(len,docs)),flush=True)


class Layer(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = nn.LayerNorm(d)
        self.qkv = nn.Linear(d,d*3,bias=False)
        self.att = nn.Linear(d,d,bias=False)
        self.post = nn.LayerNorm(d)
        self.up = nn.Linear(d,d*2,bias=False)
        self.down = nn.Linear(d*2,d,bias=False)

    def forward(self,x):
        b,n,_ = x.shape
        q,k,z = self.qkv(self.norm(x)).view(b,n,3,4,16).permute(2,0,3,1,4)
        y = F.scaled_dot_product_attention(q,k,z,is_causal=True)
        x = x + self.att(y.transpose(1,2).reshape(b,n,d))
        return x + self.down(F.relu(self.up(self.post(x))))


class Decoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.token = nn.Embedding(v,d)
        self.position = nn.Embedding(t,d)
        self.layers = nn.Sequential(Layer(),Layer())
        self.norm = nn.LayerNorm(d)
        self.head = nn.Linear(d,v,bias=False)

    def forward(self,x):
        return self.head(self.norm(self.layers(self.token(x)+self.position.weight[:x.shape[1]])))


model = Decoder()
print(sum(p.numel() for p in model.parameters()),'parameters',flush=True)
stream = torch.tensor([ids[c] for c in '\n'.join(docs)])
lines = [s.strip() for doc in docs for s in doc.splitlines()
         if len(s.strip())>4 and not s.strip().startswith(('/','*'))]
examples = torch.tensor([([1]+[ids[c] for c in s+'\n']+[0]*t)[:t+1] for s in lines])
opt = torch.optim.AdamW(model.parameters(),lr=.003)
for step in range(2600):
    if step < 1900:
        x = stream[torch.randint(len(stream)-t,(32,1))+torch.arange(t+1)]
    else:
        if step == 1900:
            opt.param_groups[0]['lr'] = .001
        x = examples[torch.randint(len(examples),(32,))]
    loss = F.cross_entropy(model(x[:,:-1]).flatten(0,1),x[:,1:].flatten(),ignore_index=0)
    opt.zero_grad()
    loss.backward()
    nn.utils.clip_grad_norm_(model.parameters(),1)
    opt.step()
    if step%200 == 0 or step==2599:
        print(step,loss.item(),flush=True)

# Store int8 tensors with independent scales. Check the quantized decoder
# against the C implementation using identical greedy decoding.
with open(root/'assistant/weights.inc','w',encoding='ascii',newline='\n') as out:
    print('#define VOCAB',v,file=out)
    print('static const unsigned vocab[] = {'+','.join(str(ord(c)) for c in alphabet)+'};',file=out)
    for i,p in enumerate(model.parameters()):
        scale = p.detach().abs().max().item()/127
        q = (p.detach()/scale).round().clamp(-127,127)
        p.data.copy_(q*scale)
        print('static const signed char w%d[] = {'%i,file=out)
        values = q.int().flatten().tolist()
        for j in range(0,len(values),32):
            print(','.join(map(str,values[j:j+32]))+',',file=out)
        print('};\n#define S%d %.12ef'%(i,scale),file=out)
with torch.no_grad():
    for prefix in ('कार्य मुख','मुद्र','स्थापय परिव','यदि '):
        seq = [1]+[ids[c] for c in prefix]
        while len(seq)<t:
            k = model(torch.tensor([seq]))[0,-1].argmax().item()
            if k<2 or alphabet[k]=='\n':
                break
            seq.append(k)
        print(''.join(alphabet[i] for i in seq[1:]),flush=True)
