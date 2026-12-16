# -*- coding: utf-8 -*-
import io
p='../长生天.html'; t=io.open(p,encoding='utf-8').read()
inject = """<script>
setTimeout(function(){
  document.documentElement.lang='uz-Cyrl';
  var q=document.getElementById('q');
  q.value='Xorazm'; q.dispatchEvent(new Event('input',{bubbles:true}));
},1200);
</script>
</body>"""
t = t.replace('</body>', inject, 1)
io.open('test_q.html','w',encoding='utf-8').write(t)
print('ok')
