package com.daye.imageexplore

/**
 * 从电脑版「图片探索浏览器 v1.8」移植过来的网页脚本。
 * 只做“读取页面信息”，不改页面状态；回传对象由 Android JS 接口接收。
 */
object Js {

    /** 探索当前页面的 pixiv 作品页入口，并附带主图预览与数量。 */
    const val URL_EXPLORE_JS = """
(function(){
  var posted=false;
  var scanDone=false, metaDone=false;
  var seen=Object.create(null), out=[];
  var meta=Object.create(null);
  var dbg={links:0,els:0,html:0,passes:0};
  var RE=/(?:https?:\/\/(?:www\.)?pixiv\.net(?:\/[a-z]{2})?)?\/artworks\/(\d+)/g;
  function foreignAt(s,idx){
    var before=s.slice(0,idx);
    var found=before.match(/https?:\/\/[^\s"'<>\\]+/g);
    if(!found||!found.length) return false;
    var last=found[found.length-1], pos=before.lastIndexOf(last);
    var tail=before.slice(pos+last.length);
    if(tail!==''&&!/^[\/?#]/.test(tail)) return false;
    return !/^https?:\/\/(?:www\.)?pixiv\.net/i.test(last);
  }
  function consider(raw){
    if(!raw) return;
    var s=String(raw).split('\\/').join('/');
    RE.lastIndex=0; var m;
    while((m=RE.exec(s))!==null){
      if(foreignAt(s,m.index)) continue;
      var u='https://www.pixiv.net/artworks/'+m[1];
      if(!seen[u]){ seen[u]=1; out.push({u:u,id:m[1]}); }
    }
  }
  function absUrl(u){
    if(!u) return '';
    u=String(u).replace(/&amp;/g,'&').trim();
    if(u.charAt(0)==='/') return location.protocol+'//'+location.host+u;
    if(/^https?:\/\//i.test(u)) return u;
    return '';
  }
  function acceptImg(u){
    var s=absUrl(u);
    if(!s) return '';
    if(!/^https?:\/\/i\.pximg\.net\//i.test(s)) return '';
    if(/\/common\//i.test(s)) return '';
    return s;
  }
  function imgFrom(el){
    if(!el||!el.querySelectorAll) return '';
    try{
      var imgs=el.querySelectorAll('img');
      for(var i=0;i<imgs.length;i++){
        var im=imgs[i], c='';
        var attrs=['src','data-src','data-original','data-lazy-src','data-url'];
        for(var k=0;k<attrs.length&&!c;k++) c=acceptImg(im.getAttribute(attrs[k]));
        if(!c){
          var ss=im.getAttribute('srcset')||im.getAttribute('data-srcset')||'';
          if(ss) c=acceptImg(ss.split(',')[0].trim().split(/\s+/)[0]);
        }
        if(c) return c;
      }
      var styled=el.querySelectorAll('[style]');
      for(var j=0;j<styled.length;j++){
        var mm=/url\(['"]?([^'")]+)['"]?\)/.exec(styled[j].getAttribute('style')||'');
        var c2=acceptImg(mm&&mm[1]); if(c2) return c2;
      }
    }catch(e){}
    return '';
  }
  function countFrom(el){
    var n=0;
    try{
      var h=el.outerHTML||'';
      var m=/(?:pageCount|illustPageCount|page_count|pageNum)\s*["']?\s*[:=]\s*["']?(\d{1,3})/i.exec(h);
      if(m){ var v=parseInt(m[1],10); if(v>=1&&v<=999) n=v; }
    }catch(e){}
    if(n>1) return n;
    try{
      var nodes=el.querySelectorAll('*');
      for(var i=0;i<nodes.length&&i<500;i++){
        var nd=nodes[i];
        if(nd.children&&nd.children.length) continue;
        var t=(nd.textContent||'').trim();
        if(!/^\d{1,3}$/.test(t)) continue;
        var v2=parseInt(t,10);
        if(v2<2||v2>999) continue;
        var cls=String(nd.className||'').toLowerCase();
        var pc=String(nd.parentElement&&nd.parentElement.className||'').toLowerCase();
        if(/page|count|multi|badge/.test(cls+' '+pc)) return v2;
      }
    }catch(e){}
    return n;
  }
  function collectMeta(){
    try{
      var links=document.querySelectorAll('a[href*="/artworks/"]');
      for(var i=0;i<links.length;i++){
        var a=links[i];
        var mm=/\/artworks\/(\d+)/.exec(a.getAttribute('href')||'');
        if(!mm) continue;
        var id=mm[1];
        if(!meta[id]) meta[id]={thumb:'',count:0};
        var box=a, thumb='', cnt=0;
        for(var up=0;up<4&&box;up++){
          if(box!==a&&box.querySelectorAll&&
             box.querySelectorAll('a[href*="/artworks/"]').length>1) break;
          var u=imgFrom(box);
          if(u){
            thumb=u; cnt=countFrom(box);
            if(cnt<2&&box.parentElement&&box.parentElement.querySelectorAll&&
               box.parentElement.querySelectorAll('a[href*="/artworks/"]').length<=1)
              cnt=Math.max(cnt,countFrom(box.parentElement));
            break;
          }
          box=box.parentElement;
        }
        if(thumb) meta[id].thumb=thumb;
        if(cnt>meta[id].count) meta[id].count=cnt;
      }
      dbg.metaCards=Object.keys(meta).length;
    }catch(e){ dbg.metaErr=String(e); }
  }
  function enrich(done){
    var finished=false;
    function finish(){ if(finished)return; finished=true; try{done();}catch(e){} }
    try{
      if(!/pixiv\.net$/i.test(location.hostname||'')||!out.length){ finish(); return; }
      var ids=out.map(function(o){return o.id;});
      if(ids.length>100) ids=ids.slice(0,100);
      var idx=0,pending=0,CONC=6;
      function next(){
        if(finished) return;
        while(pending<CONC&&idx<ids.length){
          var id=ids[idx++]; pending++;
          (function(artId){
            fetch('/ajax/illust/'+artId+'/pages',{credentials:'include',headers:{'Accept':'application/json'}})
              .then(function(r){ return r.ok?r.json():null; })
              .then(function(j){
                if(j&&j.body&&j.body.length){
                  if(!meta[artId]) meta[artId]={thumb:'',count:0};
                  meta[artId].count=Math.max(meta[artId].count,j.body.length);
                  var u=j.body[0].urls||{};
                  var t=u.thumb_mini||u.small||u.regular||'';
                  if(t&&/^https?:\/\/i\.pximg\.net\//i.test(String(t))) meta[artId].thumb=String(t);
                }
              })
              .catch(function(){})
              .then(function(){ pending--; if(pending<=0&&idx>=ids.length) finish(); else next(); });
          })(id);
        }
        if(idx>=ids.length&&pending<=0) finish();
      }
      next();
      setTimeout(finish,2500);          // 绝对超时，绝不卡住列表
    }catch(e){ finish(); }
  }
  function scan(){
    dbg.passes++;
    try{
      var links=document.querySelectorAll('a[href]');
      dbg.links=links.length;
      var ATTRS=['href','data-href','data-url','data-link','data-target','data-src','data-original'];
      for(var i=0;i<links.length;i++)
        for(var k=0;k<ATTRS.length;k++){
          try{ consider(links[i].getAttribute(ATTRS[k])); }catch(e){}
        }
      var els=document.querySelectorAll('[data-url],[data-href],[data-link],[data-target],[data-original]');
      dbg.els=els.length;
      for(var j=0;j<els.length;j++){
        consider(els[j].getAttribute('data-url'));
        consider(els[j].getAttribute('data-href'));
        consider(els[j].getAttribute('data-link'));
        consider(els[j].getAttribute('data-target'));
        consider(els[j].getAttribute('data-original'));
      }
      var html=document.documentElement.outerHTML||'';
      dbg.html=html.length;
      if(html.length>3000000) html=html.slice(0,3000000);
      consider(html);
    }catch(e){ dbg.err=String(e); }
  }
  function post(){
    if(posted) return; posted=true;
    if(out.length>1000) out=out.slice(0,1000);
    var items=out.map(function(o){
      var m=meta[o.id]||{};
      return {u:o.u,id:o.id,thumb:m.thumb||'',count:m.count||0};
    });
    try{
      if(window.Android&&window.Android.urlExploreResult)
        window.Android.urlExploreResult(JSON.stringify({urls:items,err:'',dbg:dbg}));
    }catch(e){}
  }
  try{
    scan();
    setTimeout(function(){
      try{ scan(); collectMeta(); }catch(e){}
      scanDone=true;
      enrich(function(){ metaDone=true; post(); });
    },1200);
    setTimeout(function(){ post(); },6000);   // 兜底：网络再慢也弹列表
  }catch(e){ dbg.err=String(e); post(); }
})();
"""

    /**
     * 批量取作品原图：作品编号由 Kotlin 写入 window.__SB_IDS__，
     * 不依赖 location.pathname（电脑版 v1.5 就是栽在这里）。
     */
    const val PIXIV_API_JS = """
(function(){
  var ids=[];
  try{ ids=(window.__SB_IDS__||[]).map(String); }catch(e){}
  var results=[], posted=false;
  function ext(u){
    var e=(u.split('#')[0].split('?')[0].split('.').pop()||'').toLowerCase();
    return /^[a-z0-9]{2,5}$/.test(e)?e:'jpg';
  }
  function getJson(u){
    return fetch(u,{credentials:'include',headers:{'Accept':'application/json'}})
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); });
  }
  var base=/^https?:\/\/(?:www\.)?pixiv\.net/i.test(location.origin||'')
           ? location.origin : 'https://www.pixiv.net';
  var idx=0,pending=0,CONC=5;
  function post(){
    if(posted) return; posted=true;
    try{
      if(window.Android&&window.Android.pixivPagesResult)
        window.Android.pixivPagesResult(JSON.stringify({results:results}));
    }catch(e){}
  }
  function next(){
    if(posted) return;
    while(pending<CONC&&idx<ids.length){
      var id=ids[idx++]; pending++;
      (function(artId){
        Promise.all([
          getJson(base+'/ajax/illust/'+artId).catch(function(){return null;}),
          getJson(base+'/ajax/illust/'+artId+'/pages').catch(function(){return null;})
        ]).then(function(res){
          var meta=res[0],pages=res[1],imgs=[],mw=0,mh=0;
          try{ if(meta&&meta.body){ mw=meta.body.width||0; mh=meta.body.height||0; } }catch(e){}
          if(pages&&pages.body&&pages.body.length){
            var seen={};
            pages.body.forEach(function(p){
              var urls=p.urls||{};
              var u=urls.original||urls.regular||urls.small||'';
              if(!u||seen[u]) return;
              seen[u]=1;
              imgs.push({u:u,w:p.width||mw||0,h:p.height||mh||0,e:ext(u)});
            });
          }
          results.push({id:artId,images:imgs,err:imgs.length?'':'ajax no images'});
        }).catch(function(e){
          results.push({id:artId,images:[],err:String(e)});
        }).then(function(){
          pending--;
          if(pending<=0&&idx>=ids.length) post(); else next();
        });
      })(id);
    }
    if(idx>=ids.length&&pending<=0) post();
  }
  if(!ids.length){ post(); return; }
  next();
  setTimeout(post,20000);   // 绝对超时
})();
"""
}
