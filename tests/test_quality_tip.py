"""Tương tác của mẹo chất lượng trên trang chi tiết tin."""
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "webapp" / "static" / "v2" / "pages-listings.js"


def test_quality_tip_closes_and_is_kept_in_mobile_viewport():
    """Chạy route chi tiết thật trong DOM headless tối thiểu ở khổ 390 px."""
    script = r'''
const fs=require('fs'),vm=require('vm'),routes={},winEvents={},docEvents={};
function node(name){return {name:name,style:{},children:[],parentNode:null,
  offsetWidth:240,offsetHeight:44,textContent:'',className:'',
  appendChild(x){x.parentNode=this;this.children.push(x);},
  removeChild(x){this.children=this.children.filter(y=>y!==x);x.parentNode=null;},
  contains(x){return this===x||this.children.includes(x);},
  addEventListener(type,fn){this.listeners=this.listeners||{};this.listeners[type]=fn;},
  querySelector(){return null;},querySelectorAll(){return [];} };}
const body=node('detail'), host={querySelector:()=>body};
const document={body:node('document-body'),createElement:()=>node('tip'),
  addEventListener:(t,f)=>docEvents[t]=f,removeEventListener:()=>{}};
const window={innerWidth:390,innerHeight:844,addEventListener:(t,f)=>winEvents[t]=f,
  removeEventListener:()=>{},TrueNestApp:{route:(p,t,f)=>routes[p]=f||t,refreshChrome:()=>{}},
  TrueNestAPI:{listing:()=>new Promise(()=>{}),listingClients:()=>new Promise(()=>{})},
  TrueNestPlatform:{},TrueNestUI:{ICON:{},esc:x=>x,cleanLabel:x=>x,listingTitle:x=>x,sb:()=>'',bindCalls:()=>{},
    load:()=>({reload:()=>{}})}};
global.window=window;global.document=document;Object.defineProperty(globalThis,"navigator",{value:{},configurable:true,writable:true});
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
const controller=routes['/listings/:id']({params:{id:'tg:demo'},el:host,setTitle:()=>{}});
const click=body.listeners.click;
const trigger={getAttribute:()=> 'Thêm Số tầng nhà để tăng điểm chất lượng tin (+6 điểm)',
  getBoundingClientRect:()=>({left:0,width:18,top:70,bottom:90}),closest:s=>s==='[data-tip]'?trigger:null};
const outside={closest:()=>null};
click({target:trigger});
let pop=body.children[0];
if(!pop || +pop.style.left.replace('px','')<0 || +pop.style.left.replace('px','')+pop.offsetWidth>390) throw Error('tip bị cắt ngoài khổ 390px');
click({target:outside}); if(body.children.length) throw Error('tap ngoài không đóng tip');
click({target:trigger}); click({target:trigger}); if(body.children.length) throw Error('tap trigger lần hai không đóng tip');
click({target:trigger}); winEvents.scroll(); if(body.children.length) throw Error('cuộn không đóng tip');
click({target:trigger}); docEvents.keydown({key:'Escape'}); if(body.children.length) throw Error('Escape không đóng tip');
click({target:trigger}); controller.onHide();
if(body.children.length) throw Error('ẩn route không đóng tip');
'''
    subprocess.run(["node", "-e", script, str(PAGES)], check=True, text=True)
