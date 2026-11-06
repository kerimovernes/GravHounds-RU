#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/mman.h>
#include <asm/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <signal.h>
#include <ucontext.h>
static void h(int n,siginfo_t*i,void*u){ucontext_t*c=u;greg_t*g=c->uc_mcontext.gregs;
 uint64_t rip=g[REG_RIP];
 if(rip<0xc000000 && rip>0x1000){ // unresolved IAT entry: RVA of IMAGE_IMPORT_BY_NAME
  char*nm=(char*)(0x140000000ULL+rip+2); void*A=(void*)g[REG_RCX],*B=(void*)g[REG_RDX]; size_t L=g[REG_R8]; uint64_t ret=0;
  if(!strcmp(nm,"memcpy")||!strcmp(nm,"memmove")){memmove(A,B,L);ret=(uint64_t)A;}
  else if(!strcmp(nm,"memset")){memset(A,(int)g[REG_RDX],L);ret=(uint64_t)A;}
  else if(!strcmp(nm,"memcmp")){ret=memcmp(A,B,L);}
  else dprintf(2,"import call: %s\n",nm);
  g[REG_RAX]=ret;
  uint64_t*sp=(uint64_t*)g[REG_RSP]; g[REG_RIP]=sp[0]; g[REG_RSP]+=8; return;}
 dprintf(2,"SIG %d addr=%p rip=%llx\n",n,i->si_addr,(long long)rip); _exit(9);}
typedef long long __attribute__((ms_abi)) (*dec_t)(const void*,long long,void*,long long,int,int,int,void*,long long,void*,void*,void*,long long,int);
int main(int c,char**v){
 struct sigaction sa={0};sa.sa_sigaction=h;sa.sa_flags=SA_SIGINFO|SA_NODEFER;sigaction(SIGSEGV,&sa,0);sigaction(SIGILL,&sa,0);sigaction(SIGBUS,&sa,0);
 FILE*f=fopen(v[1],"rb"); fseek(f,0,SEEK_END); long sz=ftell(f); fseek(f,0,SEEK_SET);
 uint8_t*b=malloc(sz); fread(b,1,sz,f); fclose(f);
 uint32_t pe=*(uint32_t*)(b+0x3c); uint16_t ns=*(uint16_t*)(b+pe+6),opt=*(uint16_t*)(b+pe+20);
 uint64_t base=*(uint64_t*)(b+pe+48); uint32_t img=*(uint32_t*)(b+pe+80);
 uint8_t*m=mmap((void*)base,img,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
 if(m==MAP_FAILED){perror("mmap");return 2;}
 memcpy(m,b,0x1000);
 for(int i=0;i<ns;i++){uint8_t*s=b+pe+24+opt+40*i;uint32_t va=*(uint32_t*)(s+12),rs=*(uint32_t*)(s+16),rp=*(uint32_t*)(s+20);memcpy(m+va,b+rp,rs);}
 free(b);
 static uint8_t teb[0x4000]; static uint64_t tls[64]; *(void**)(teb+0x58)=tls; *(void**)(teb+0x30)=teb;
 syscall(SYS_arch_prctl,ARCH_SET_GS,teb);
 dec_t d=(dec_t)(m+strtoul(v[2],0,16));
 FILE*in=fopen(v[3],"rb"),*out=fopen(v[4],"wb");
 void*mem=malloc(64<<20); uint8_t*cb=malloc(1<<24),*rb=malloc(1<<24);
 uint32_t h[2];long tot=0;
 while(fread(h,4,2,in)==2){fread(cb,1,h[0],in);
  long long r=d(cb,h[0],rb,h[1],1,0,0,0,0,0,0,mem,64<<20,3);
  if(r!=h[1]){fprintf(stderr,"fail %lld != %u\n",r,h[1]);return 3;}
  fwrite(rb,1,r,out);tot+=r;}
 fclose(out);printf("ok %ld\n",tot);return 0;}
