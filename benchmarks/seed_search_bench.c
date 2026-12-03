/* Per-candidate cost of a 32-bit seed search (Weak-RNG path, Rhysida-like pipeline).
 * For each candidate seed s:
 *   1. ChaCha20 PRNG: key = 32 bytes derived from the 4-byte seed (LibTomCrypt chacha20_prng
 *      style: entropy buffer -> 32-byte key + 8-byte IV), one 64-byte ChaCha20 block
 *   2. take 32-byte AES-256 file key + 16-byte IV from the PRNG output
 *   3. AES-256 key schedule and one AES-CTR block (16 bytes) of a known ciphertext
 *   4. compare with the expected plaintext header
 * Build: gcc -O3 -march=native seed_search_bench.c -lcrypto -lpthread -o bench
 * Run:   ./bench <candidates> <threads>
 * The figure is a CPU measurement of the cryptographic core only; file ordering, timing
 * windows and I/O (needed in the real Rhysida case) are not included. */
#include <openssl/evp.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define ROTL(a,b) (((a)<<(b))|((a)>>(32-(b))))
#define QR(a,b,c,d) (a+=b,d^=a,d=ROTL(d,16),c+=d,b^=c,b=ROTL(b,12),a+=b,d^=a,d=ROTL(d,8),c+=d,b^=c,b=ROTL(b,7))
static void chacha20_block(const uint32_t in[16], uint8_t out[64]){
  uint32_t x[16]; memcpy(x,in,64);
  for(int i=0;i<10;i++){QR(x[0],x[4],x[8],x[12]);QR(x[1],x[5],x[9],x[13]);QR(x[2],x[6],x[10],x[14]);QR(x[3],x[7],x[11],x[15]);
    QR(x[0],x[5],x[10],x[15]);QR(x[1],x[6],x[11],x[12]);QR(x[2],x[7],x[8],x[13]);QR(x[3],x[4],x[9],x[14]);}
  for(int i=0;i<16;i++){uint32_t v=x[i]+in[i];memcpy(out+4*i,&v,4);}
}
typedef struct{uint64_t start,count;uint64_t hits;}job;
static uint8_t CT[16], PT[16];
static void derive(uint32_t seed,uint8_t key[32],uint8_t iv[16]){
  uint8_t ent[40]={0}; for(int i=0;i<40;i++) ent[i]=((uint8_t*)&seed)[i%4]^(uint8_t)i;   /* entropy buffer from the seed */
  uint32_t st[16]={0x61707865,0x3320646e,0x79622d32,0x6b206574}; memcpy(st+4,ent,32); st[12]=0; memcpy(st+14,ent+32,8);
  uint8_t ks[64]; chacha20_block(st,ks); memcpy(key,ks,32); memcpy(iv,ks+32,16);
}
static void *worker(void *a){
  job *j=a; EVP_CIPHER_CTX *c=EVP_CIPHER_CTX_new(); uint8_t key[32],iv[16],out[16]; int ol;
  for(uint64_t s=j->start;s<j->start+j->count;s++){
    derive((uint32_t)s,key,iv);
    EVP_EncryptInit_ex(c,EVP_aes_256_ctr(),NULL,key,iv); EVP_EncryptUpdate(c,out,&ol,CT,16);
    if(!memcmp(out,PT,16)) j->hits++;
  }
  EVP_CIPHER_CTX_free(c); return NULL;
}
int main(int argc,char**argv){
  uint64_t n=argc>1?strtoull(argv[1],0,10):2000000; int t=argc>2?atoi(argv[2]):1;
  uint32_t secret=(uint32_t)(n/2); uint8_t key[32],iv[16]; int ol; memcpy(PT,"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n\0",16);
  derive(secret,key,iv); EVP_CIPHER_CTX *c=EVP_CIPHER_CTX_new(); EVP_EncryptInit_ex(c,EVP_aes_256_ctr(),NULL,key,iv); EVP_EncryptUpdate(c,CT,&ol,PT,16); EVP_CIPHER_CTX_free(c);
  pthread_t th[64]; job js[64]; struct timespec a,b; clock_gettime(CLOCK_MONOTONIC,&a);
  for(int i=0;i<t;i++){js[i]=(job){i*(n/t),n/t,0};pthread_create(&th[i],0,worker,&js[i]);}
  uint64_t hits=0; for(int i=0;i<t;i++){pthread_join(th[i],0);hits+=js[i].hits;}
  clock_gettime(CLOCK_MONOTONIC,&b); double sec=(b.tv_sec-a.tv_sec)+(b.tv_nsec-a.tv_nsec)/1e9;
  printf("{\"candidates\":%llu,\"threads\":%d,\"seconds\":%.3f,\"rate_per_s\":%.0f,\"hits\":%llu,\"projected_2^32_seconds\":%.1f}\n",
    (unsigned long long)n,t,sec,n/sec,(unsigned long long)hits,4294967296.0/(n/sec));
  return hits==1?0:1;
}
