// Optional stdio bridge. Source is passed as bytes, never a shell command.
import {createInterface} from 'node:readline';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const binary = name => fileURLToPath(new URL('./'+name+(process.platform==='win32'?'.exe':''),import.meta.url));
const tools = [
  ['suggest','Rank up to three PEACOCK lines. Supply text through the cursor.'],
  ['fix','Preview missing semicolon repairs accepted by the native compiler.'],
  ['check','Compile trusted PEACOCK source without executing it. Native subset only.']
].map(([name,description])=>({name,description,inputSchema:{
  type:'object',properties:{source:{type:'string'}},required:['source'],additionalProperties:false
}}));

function invoke(name,arg,input) {
  const result=spawnSync(binary(name),[arg],{input,timeout:10000,maxBuffer:2097152,windowsHide:true});
  if(result.error) throw result.error;
  return result;
}
function call({name,arguments:args}={}) {
  if(!tools.some(t=>t.name===name)||typeof args?.source!=='string' ||
     Buffer.byteLength(args.source)>262144 || args.source.includes('\0')) throw Error('Invalid tool or source');
  const source=args.source;
  let text=source;
  if(name!=='check') {
    const response=invoke('peacock-assist',name,source);
    if(response.status!==0) throw Error('Assistant rejected input');
    text=response.stdout.toString();
  }
  if(name!=='suggest') {
    const checked=invoke('peacockvm','--emit',text);
    if(checked.status!==0) throw Error(checked.stderr.toString()||'Native compilation failed');
    if(name==='check') text='Accepted by the native PEACOCK compiler';
  }
  return {content:[{type:'text',text}]};
}

function handle(req) {
  const reply={jsonrpc:'2.0',id:req?.id??null};
  if(req?.jsonrpc!=='2.0'||typeof req.method!=='string')
    return {...reply,error:{code:-32600,message:'Invalid Request'}};
  if(!Object.hasOwn(req,'id')) return;
  switch(req.method) {
    case 'initialize':
      reply.result={protocolVersion:'2025-06-18',capabilities:{tools:{}},
                    serverInfo:{name:'peacock',version:'0.8.0'}};
      break;
    case 'ping': reply.result={}; break;
    case 'tools/list': reply.result={tools}; break;
    case 'tools/call':
      try { reply.result=call(req.params); }
      catch(error) { reply.result={isError:true,content:[{type:'text',text:error.message}]}; }
      break;
    default: reply.error={code:-32601,message:'Method not found'};
  }
  return reply;
}
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})) {
  try {
    const response=handle(JSON.parse(line));
    if(response) console.log(JSON.stringify(response));
  } catch {
    console.log(JSON.stringify({jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}}));
  }
}
