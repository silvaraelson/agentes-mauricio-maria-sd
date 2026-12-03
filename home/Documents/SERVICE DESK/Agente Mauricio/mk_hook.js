// Amortecedor de popups do MK (16/11/2026): cole no javascript_tool da aba do MK ANTES de clicar no ✓ do assistente
// (MAC, alteracoes gerais). Troca alert/confirm/prompt/beforeunload por versoes silenciosas em todas as frames
// de mesma origem, para o Chrome nao abrir o popup nativo que trava a aba ("Script injection timed out").
// Depois confira window.__log (mensagens engolidas). Reaplique se o assistente/frames forem recarregados.
(function(){
  const out=[];
  function hook(w,tag){try{
    if(!w.__log) w.__log=[];
    w.alert=function(m){w.__log.push('alert:'+m);};
    w.confirm=function(m){w.__log.push('confirm:'+m);return true;};
    w.prompt=function(m,d){w.__log.push('prompt:'+m);return d||'';};
    w.onbeforeunload=null;
    try{w.addEventListener('beforeunload',function(e){e.stopImmediatePropagation();},true);}catch(e){}
    for(let i=0;i<w.frames.length;i++){hook(w.frames[i],tag+'>'+i);}
  }catch(e){out.push(tag+':sem acesso (outra origem)');}}
  hook(window,'top');
  return out.length+' frames sem acesso';
})()
