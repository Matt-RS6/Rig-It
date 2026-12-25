// test helper: runs what the shell writes to savegames/eval.asdata (see live.sh). Not part of the game
int seen=0; float t=0; void main(){}
void frameStep(float dt){ t+=dt; if(t<0.3f) return; t=0; LocalStorageClass@ d=LocalStorageClass("eval","e","Savegames"); int n=d.getInt("n"); if(n==seen||n==0) return; seen=n;
 game.pushMessage(MSG_APP_LOAD_SCRIPT_REQUESTED, {{"filename","ev"+n+".as"},{"buffer",d.getString("code")},{"category",SCRIPT_CATEGORY_CUSTOM}}); }
