// In-page search and contents highlighting for View online pages
(function(){
  var art=document.querySelector('.doc-text'), q=document.getElementById('dq'); if(!art||!q) return;
  var marks=[], cur=-1, count=document.getElementById('dcount'), t;
  function clear(){marks.forEach(function(m){var p=m.parentNode;p.replaceChild(document.createTextNode(m.textContent),m);p.normalize()});marks=[];cur=-1}
  function run(){clear();var s=q.value.trim();if(s.length<2){count.textContent='';return}
    var re=new RegExp(s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'gi');
    art.querySelectorAll('p,h2').forEach(function(el){if(el.classList.contains('doc-note'))return;
      var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,list=[];while(n=w.nextNode())list.push(n);
      list.forEach(function(n){var v=n.nodeValue,m,last=0,f=document.createDocumentFragment(),hit=false;re.lastIndex=0;
        while((m=re.exec(v))){hit=true;f.appendChild(document.createTextNode(v.slice(last,m.index)));var k=document.createElement('mark');k.textContent=m[0];f.appendChild(k);marks.push(k);last=m.index+m[0].length}
        if(hit){f.appendChild(document.createTextNode(v.slice(last)));n.parentNode.replaceChild(f,n)}})});
    count.textContent=marks.length?marks.length+' found':'No match';if(marks.length)go(0)}
  function go(i){if(!marks.length)return;if(cur>=0)marks[cur].classList.remove('on');cur=(i+marks.length)%marks.length;marks[cur].classList.add('on');marks[cur].scrollIntoView({block:'center'});count.textContent=(cur+1)+' of '+marks.length}
  q.addEventListener('input',function(){clearTimeout(t);t=setTimeout(run,200)});
  q.addEventListener('keydown',function(ev){if(ev.key==='Enter'){ev.preventDefault();go(cur+(ev.shiftKey?-1:1))}});
  document.getElementById('dnext').addEventListener('click',function(){go(cur+1)});
  document.getElementById('dprev').addEventListener('click',function(){go(cur-1)});
})();
