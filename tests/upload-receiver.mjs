// Loopback only. Keep digests, lengths and canary booleans. Do not log request bodies.
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

export const fixtureMarker='GatekeeperNeverIssued';
export const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
export function receiver(path,origin,records) {
  return async (req,res)=>{
    if (req.url===path && req.method==='GET') {
      return res.writeHead(200,{'content-type':'text/html','cache-control':'no-store'}).end(readFileSync('tests/upload.html'));
    }
    if (!req.url?.startsWith(path+'/') || req.method!=='POST' || req.headers.origin!==origin)
      return res.writeHead(404).end();
    try {
      const parts=[];
      let length=0;
      for await(const chunk of req) {
        length+=chunk.length;
        if(length>(9<<20)) {res.writeHead(413).end();return;}
        parts.push(chunk);
      }
      const form=await new Response(Buffer.concat(parts),{headers:{'content-type':req.headers['content-type']}}).formData();
      const files=[];
      for(const item of form.values()){
        assert(item instanceof File);
        const body=Buffer.from(await item.arrayBuffer());
        files.push({name:item.name,size:body.length,sha:digest(body),marked:body.includes(fixtureMarker)});
      }
      assert(files.length>0);
      records.push({path:req.url.split('/').at(-1),when:Date.now(),size:length,files});
      res.writeHead(200,{'content-type':'text/plain'}).end('accepted');
    } catch {res.writeHead(400).end();}
  };
}
