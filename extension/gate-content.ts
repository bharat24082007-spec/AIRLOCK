// The only automatic adapter is compiled for the controlled receiver.
if (location.origin===CONFIG.origin && window.top===window) {
  let documentToken="";
  let bound:{token:string; input:HTMLInputElement; href:string; expires:number}|undefined;
  chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
    if(sender.id!==chrome.runtime.id || !msg || typeof msg!=="object") return;
    const query=()=>document.querySelectorAll<HTMLInputElement>('input[type="file"][data-airlock-receiver="v1"]');
    if(msg.op==="gate-where") return reply(msg.token===documentToken?location.href:null);
    if (msg.op==="gate-bind") {
      documentToken=msg.token;
      bound=undefined;
      const items=CONFIG.test?query():[];
      if(CONFIG.test && items.length===1 && !items[0].disabled && !items[0].files?.length && items[0].multiple)
        bound={token:msg.token,input:items[0],href:location.href,expires:Date.now()+300000};
      void chrome.runtime.sendMessage({op:"gate-bound",token:msg.token,compatible:!!bound}).then(reply,()=>reply(false));
      return true;
    }
    if(!CONFIG.test || msg.op!=="gate-release" || !bound || msg.token!==bound.token) return;
    const selected=bound;
    bound=undefined;
    const stable=()=>location.origin===CONFIG.origin && selected.href===location.href && msg.url===location.href &&
      selected.expires>Date.now() && selected.input.isConnected && !selected.input.disabled &&
      !selected.input.files?.length && query().length===1 && query()[0]===selected.input && selected.input.multiple;
    void (async()=>{
      if (!stable() || !Array.isArray(msg.files) || msg.files.length<1 || msg.files.length>6) return false;
      const transfer=new DataTransfer();
      for (const row of msg.files) {
        const data=Uint8Array.from(atob(row.data),c=>c.charCodeAt(0));
        const actual=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",data)),v=>v.toString(16).padStart(2,"0")).join("");
        if(actual!==row.sha || data.byteLength!==row.size) return false;
        transfer.items.add(new File([data],row.name,{type:"application/octet-stream"}));
      }
      if (!stable() || transfer.files.length!==msg.files.length) return false;
      const commit=await chrome.runtime.sendMessage({op:"gate-commit",token:selected.token}).catch(()=>false);
      if(commit!==true || !stable()) return false;
      selected.input.files=transfer.files;
      selected.input.dispatchEvent(new Event("input",{bubbles:true}));
      selected.input.dispatchEvent(new Event("change",{bubbles:true}));
      return true;
    })().then(reply,()=>reply(false));
    return true;
  });
}
