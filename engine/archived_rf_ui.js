(function(){
 const point=document.getElementById('reviewPoint'),canvas=document.getElementById('reviewAscan');if(!point||!canvas)return;
 const holder=document.createElement('div');point.after(holder);
 const view=ArchivedRF.controls(holder,canvas,()=>samples[Number(point.value)],T,{bscan:document.getElementById('reviewBscan'),getSamples:()=>samples,getIndex:()=>Number(point.value),scope:document.getElementById('reviewScope')});
 const previous=drawRecordedReview;drawRecordedReview=function(){previous();view.render();};
 point.onchange=()=>drawRecordedReview();drawRecordedReview();
})();
