/* One physical RF belongs to one frozen pose/configuration. */
const ElasticTransaction=(()=>{
 const clone=v=>JSON.parse(JSON.stringify(v));
 function create(){let wanted=null,flight=null,result=null,error=null,last=null,sequence=0;
  return {
   setInput(input,configuration){const fingerprint=JSON.stringify({input,configuration});if(wanted?.fingerprint!==fingerprint){wanted={fingerprint,input:clone(input),configuration:clone(configuration)};flight=null;last=null;result=null;error=null;}return fingerprint;},
   next(){if(!wanted||flight||result||last===wanted.fingerprint)return null;flight={request_id:String(Date.now())+'_'+(++sequence),fingerprint:wanted.fingerprint,input:clone(wanted.input)};last=wanted.fingerprint;return clone(flight);},
   receive(message){if(!flight||message.request_id!==flight.request_id)return false;flight=null;if(message.fingerprint!==wanted?.fingerprint){error='RF_RESPONSE_FINGERPRINT_MISMATCH';result=null;return false;}if(message.error){error=message.error;result=null;return false;}if(!message.rf)return false;result=clone(message);error=null;return true;},
   retry(){flight=null;last=null;error=null;result=null;},
   cancel(){wanted=null;flight=null;result=null;error=null;last=null;},
   get ready(){return !!result&&result.fingerprint===wanted?.fingerprint;},get pending(){return !!flight;},get error(){return error;},get fingerprint(){return wanted?.fingerprint;},get evaluationSeconds(){return result?.rf?.evaluation_seconds??null;},
   snapshot(){if(!this.ready)throw Error('RF_NOT_CURRENT');return clone(result.rf);}
  };
 }
 return {create};
})();
if(typeof module!=='undefined')module.exports=ElasticTransaction;
