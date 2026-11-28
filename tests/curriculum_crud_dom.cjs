// Uses rendered test-server edit forms saved by curriculum_crud_http.py.
const {JSDOM,VirtualConsole}=require('jsdom');
const fs=require('node:fs');
const assert=require('node:assert/strict');
let checks=0;
const check=(value,label)=>{assert.ok(value,label);checks++;console.log('PASS',label);};
async function page(kind){
  const errors=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e));
  const dom=new JSDOM(fs.readFileSync(`tests/.artifacts/crud-${kind}-edit.html`,'utf8'),{url:'http://localhost:8090',runScripts:'outside-only',pretendToBeVisual:true,virtualConsole:vc});
  const w=dom.window;w.TextEncoder=TextEncoder;
  w.Range.prototype.getBoundingClientRect=()=>({left:0,right:0,top:0,bottom:0,width:0,height:0});w.Range.prototype.getClientRects=()=>[];w.HTMLElement.prototype.scrollIntoView=()=>{};
  w.eval(fs.readFileSync('public/assets/jquery.min.js','utf8'));
  w.eval(fs.readFileSync('public/assets/app.js','utf8'));
  w.eval(fs.readFileSync('public/assets/vendor/quill/quill.js','utf8'));
  w.eval(fs.readFileSync('public/assets/rich-editor.js','utf8'));
  await new Promise(resolve=>w.setTimeout(resolve,30));
  const form=w.document.querySelector('form.form-stack');
  const editors=[...form.querySelectorAll('.ql-container')].map(n=>w.Quill.find(n));
  check(editors.length===(kind==='question'?6:1)&&editors.every(Boolean),`${kind} edit initializes rich editors`);
  check([...form.querySelectorAll('textarea.rich-editor')].every(n=>n.hidden),`${kind} edit hides fallback after successful initialization`);
  if(kind==='question'){
    check(editors[0].root.querySelector('strong')&&editors[0].root.querySelector('img'),'question edit restores formatted text and image');
    check(editors[1].root.querySelector('img'),'question edit restores image-only choice');
    check(form.elements.answer.value==='2','answer selection is retained');
    const event=new w.Event('submit',{bubbles:true,cancelable:true});form.dispatchEvent(event);
    check(!event.defaultPrevented&&form.elements.prompt.value.includes('<strong>'),'unchanged edited question submits valid HTML');
  }else if(kind==='article'){
    check(editors[0].root.querySelector('strong')&&editors[0].root.querySelector('img'),'activity edit restores HTML and image');
  }else{
    check(editors[0].getText().includes('Legacy <literal>')&&!editors[0].root.querySelector('literal'),'legacy plaintext stays literal in edit form');
  }
  if(kind==='video'){
    const source=form.elements.video_source,video=form.elements.video,url=form.elements.external_url;
    const select=value=>{source.value=value;source.dispatchEvent(new w.Event('change',{bubbles:true}));};
    check(video.disabled&&url.disabled,'keep original video disables replacement inputs');
    select('upload');check(!video.disabled&&url.disabled,'upload replacement enables only MP4 input');
    select('external');check(video.disabled&&!url.disabled,'external replacement enables only link input');
    select('keep');check(video.disabled&&url.disabled,'switching back preserves original video selection');
    check(form.querySelector('input[type=hidden][name=kind]').value==='video'&&form.querySelector('#lesson-kind').disabled,'editing keeps activity kind fixed');
  }
  check(errors.length===0,`${kind} edit has no DOM runtime errors`);w.close();
}
(async()=>{for(const kind of ['question','article','video','assignment','quiz'])await page(kind);console.log(`All ${checks} curriculum edit DOM checks passed.`);})().catch(e=>{console.error(e);process.exitCode=1;});
