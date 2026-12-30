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
/* keyscan: for every export-bundle chunk in a .utoc container, print
   "<toc index>\t<32-hex FText key>" for each FString-serialized key found. */
static int ishex(uint8_t c){return (c>='0'&&c<='9')||(c>='A'&&c<='F');}
int main(int c,char**v){ // exe rva utoc ucasbase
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
 f=fopen(v[3],"rb"); fseek(f,0,SEEK_END); sz=ftell(f); fseek(f,0,SEEK_SET); uint8_t*u=malloc(sz); fread(u,1,sz,f); fclose(f);
 uint32_t hs=*(uint32_t*)(u+20),te=*(uint32_t*)(u+24),cb=*(uint32_t*)(u+28),bs=*(uint32_t*)(u+44),seeds=*(uint32_t*)(u+84),np=*(uint32_t*)(u+96);
 uint64_t psz=*(uint64_t*)(u+88);
 uint8_t*ids=u+hs,*ol=u+hs+te*12,*tb=u+hs+te*12+te*10+seeds*4+np*4;
 char nm[1024]; FILE*part[8]={0};
 for(int p=0;p<8;p++){ if(p==0)snprintf(nm,1024,"%s.ucas",v[4]); else snprintf(nm,1024,"%s_s%d.ucas",v[4],p); part[p]=fopen(nm,"rb"); }
 void*mem=malloc(64<<20); uint8_t*cbuf=malloc(1<<20),*rb=malloc(1<<20);
 long cap=64<<20; uint8_t*chunk=malloc(cap); long keys=0,scanned=0;
 for(uint32_t e=0;e<te;e++){
  if(ids[e*12+11]!=1) continue;               /* EIoChunkType::ExportBundleData */
  uint64_t off=0,len=0; for(int k=0;k<5;k++){off=(off<<8)|ol[e*10+k]; len=(len<<8)|ol[e*10+5+k];}
  if(len==0||len>(uint64_t)cap) continue;
  uint64_t b0=off/bs,b1=(off+len-1)/bs; long w=0; int okc=1;
  for(uint64_t bi=b0;bi<=b1&&okc;bi++){
   uint8_t*q=tb+12*bi; uint64_t co=0;memcpy(&co,q,5); uint32_t cs=0,us=0;memcpy(&cs,q+5,3);memcpy(&us,q+8,3); int me=q[11];
   int pi=co/psz; uint64_t po=co%psz; if(pi>7||!part[pi]){okc=0;break;}
   fseeko(part[pi],po,SEEK_SET); if(fread(cbuf,1,cs,part[pi])!=cs){okc=0;break;}
   uint8_t*o=rb; if(me==0){o=cbuf;} else { long long r=d(cbuf,cs,rb,us,1,0,0,0,0,0,0,mem,64<<20,3); if(r!=us){okc=0;break;} }
   memcpy(chunk+w,o,us); w+=us;
  }
  if(!okc) continue;
  uint8_t*cd=chunk+(off%bs); long n=len; scanned++;
  for(long i=0;i+37<=n;i++){
   if(cd[i]==33&&cd[i+1]==0&&cd[i+2]==0&&cd[i+3]==0&&cd[i+36]==0){
    int ok=1; for(int k=0;k<32;k++) if(!ishex(cd[i+4+k])){ok=0;break;}
    if(ok){ long a=i>=512?i-512:0, z=i+37+4096<n?i+37+4096:n;
      printf("%u\t%.32s\t%ld\t",e,cd+i+4,i-a); for(long k=a;k<z;k++) printf("%02x",cd[k]); printf("\n"); keys++; i+=36; }
   }
  }
 }
 fprintf(stderr,"chunks scanned %ld keys %ld\n",scanned,keys); return 0;}
