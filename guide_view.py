"""Keep a trusted guide's internal anchors inside its own embedded document."""
ANCHOR_SCRIPT = r'''<script>
document.addEventListener('click',function(event){
 const a=event.target.closest('a[href^="#"]');if(!a)return;
 const hash=a.getAttribute('href');if(!hash||hash==='#')return;
 let target;try{target=document.getElementById(decodeURIComponent(hash.slice(1)));}catch(e){return;}
 if(target){event.preventDefault();event.stopPropagation();window.scrollTo({top:Math.max(0,target.getBoundingClientRect().top+window.scrollY-(document.querySelector('nav')?.getBoundingClientRect().height||0)-16),left:0,behavior:'auto'});}
},true);
</script>'''

def embedded_guide(html):
    if '</body>' in html:
        return html.replace('</body>', ANCHOR_SCRIPT + '</body>')
    return html + ANCHOR_SCRIPT
