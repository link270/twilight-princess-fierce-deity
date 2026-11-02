// Dusklight 2.0.3: read-only resource-consumer audit, no animation/gameplay writes.
#include "mods/service.hpp"
#include "mods/svc/hook.hpp"
#include "mods/svc/log.h"
#include "d/actor/d_a_alink.h"
#include "d/d_com_inf_game.h"
#include "JSystem/JKernel/JKRArchive.h"
#include "consumer-audit-fingerprints.hpp"
#include <cstdint>
#include <cstdio>
#include <cstring>
DEFINE_MOD();
IMPORT_SERVICE(HookService, svc_hook);
IMPORT_SERVICE(LogService, svc_log);
DEFINE_HOOK(&daAlink_c::setFaceBck, FaceConsumerAudit);
DEFINE_HOOK(&daAlink_c::playFaceTextureAnime, FaceFrameAudit);
DEFINE_HOOK(&daAlink_c::setItemMatrix, HandWeaponAudit);
namespace {
bool indexed_audited=false;
std::uint64_t last_hash=0;
unsigned records=0;
bool evaluated[sizeof(kFacialConsumerFingerprints)/sizeof(kFacialConsumerFingerprints[0])][5]={};
std::uint32_t be32(const unsigned char* p) { return (std::uint32_t(p[0])<<24)|(std::uint32_t(p[1])<<16)|(std::uint32_t(p[2])<<8)|p[3]; }
std::uint64_t fnv(const unsigned char* p, unsigned n) { std::uint64_t h=14695981039346656037ULL;for(unsigned i=0;i<n;++i){h^=p[i];h*=1099511628211ULL;}return h; }
void audit_indexed_resources() {
    auto* archive=dComIfGp_getAnmArchive();
    if(indexed_audited || !archive) return;
    indexed_audited=true;
    alignas(32) unsigned char buffer[0xC00];
    unsigned checked=0,patched=0,stock=0,unknown=0;
    for(const auto& e:kFacialConsumerFingerprints) {
        if(e.raw_shipped_hash==e.raw_stock_hash) continue;
        std::memset(buffer,0,sizeof(buffer));
        const auto read=JKRReadIdxResource(buffer,sizeof(buffer),e.index,archive);
        const unsigned n=std::memcmp(buffer,"J3D1bck1",8)==0 ? be32(buffer+8) : 0;
        const auto h=n>=32 && n<=sizeof(buffer) ? fnv(buffer,n) : 0;
        const bool good=read>0 && n==e.shipped_size && h==e.raw_shipped_hash;
        const bool original=read>0 && n==e.stock_size && h==e.raw_stock_hash;
        ++checked;if(good)++patched;else if(original)++stock;else ++unknown;
        char msg[256];std::snprintf(msg,sizeof(msg),"FD indexed face %s id=%u bytes=%u status=%s fnv=%016llx",e.name,unsigned(e.index),n,good?"patched":(original?"stock":"unknown"),static_cast<unsigned long long>(h));
        svc_log->info(mod_ctx,msg);
    }
    char msg[160];std::snprintf(msg,sizeof(msg),"FD indexed audit checked=%u patched=%u stock=%u unknown=%u",checked,patched,stock,unknown);svc_log->info(mod_ctx,msg);
}
void after_frame(ModContext*,void* args,void*,void*) {
    auto* link=mods::arg<daAlink_c*>(args,0);if(!link)return;
    auto& heap=link->mFaceBckHeap;const auto* b=heap.getBuffer();
    if(!b||heap.getBufferSize()<32||std::memcmp(b,"J3D1bck1",8))return;
    const unsigned n=be32(b+8);if(n<32||n>heap.getBufferSize()||n>0xC00)return;
    const auto h=fnv(b,n);auto* animation=link->mFaceBck.getBckAnm();if(!animation)return;
    const float frame=animation->getFrame();const unsigned bucket=frame<10?0:(frame<20?1:(frame<30?2:(frame<40?3:4)));
    for(unsigned i=0;i<sizeof(kFacialConsumerFingerprints)/sizeof(kFacialConsumerFingerprints[0]);++i) {
        const auto& e=kFacialConsumerFingerprints[i];
        if(!((n==e.shipped_size&&h==e.shipped_hash)||(n==e.stock_size&&h==e.stock_hash)))continue;
        if(evaluated[i][bucket])return;evaluated[i][bucket]=true;
        J3DTransformInfo mouth{},chin{};animation->getTransform(4,&mouth);animation->getTransform(1,&chin);
        char msg[320];std::snprintf(msg,sizeof(msg),"FD evaluated face name=%s frame=%.3f status=%s mouth_r=(%d,%d,%d) mouth_t=(%.5f,%.5f,%.5f) chin_r=(%d,%d,%d)",e.name,frame,h==e.shipped_hash?(e.stock_hash==e.shipped_hash?"unchanged":"patched"):"stock",int(mouth.mRotation.x),int(mouth.mRotation.y),int(mouth.mRotation.z),mouth.mTranslate.x,mouth.mTranslate.y,mouth.mTranslate.z,int(chin.mRotation.x),int(chin.mRotation.y),int(chin.mRotation.z));svc_log->info(mod_ctx,msg);return;
    }
}
void after_items(ModContext*,void* args,void*,void*) {
    auto* link=mods::arg<daAlink_c*>(args,0);if(!link||!link->mpLinkModel||link->mpLinkModel->getModelData()->getJointNum()<11)return;
    const unsigned lower=link->mUnderAnmHeap[0].getIdx(),upper=link->mUpperAnmHeap[0].getIdx();
    const char* sword=link->mSwordModel==link->mpSwAModel?"al_swa":(link->mSwordModel==link->mpSwMModel?"al_swm":(link->mSwordModel==link->mWoodSwordModel?"al_swb":"other"));
    const std::uint64_t key=(std::uint64_t(lower)<<40)|(std::uint64_t(upper)<<24)|(std::uint64_t(link->mLeftHandIndex)<<16)|(std::uint64_t(link->mRightHandIndex)<<8)|link->mLeftItemJntNo;
    static std::uint64_t previous=~std::uint64_t(0);static unsigned count=0;if(key==previous||count>=256)return;previous=key;++count;
    MtxP h=link->mpLinkModel->getAnmMtx(9),w=link->mpLinkModel->getAnmMtx(10);float relative[3][4]{};
    for(int r=0;r<3;++r)for(int c=0;c<4;++c)for(int k=0;k<3;++k)relative[r][c]+=h[k][r]*(c==3?(w[k][3]-h[k][3]):w[k][c]);
    char msg[360];std::snprintf(msg,sizeof(msg),"FD hand state left=%u right=%u sword=%s itemJoint=%u lower=%u upper=%u weaponRelativeR0=(%.4f,%.4f,%.4f) T=(%.4f,%.4f,%.4f)",unsigned(link->mLeftHandIndex),unsigned(link->mRightHandIndex),sword,unsigned(link->mLeftItemJntNo),lower,upper,relative[0][0],relative[0][1],relative[0][2],relative[0][3],relative[1][3],relative[2][3]);svc_log->info(mod_ctx,msg);
}
void after_face(ModContext*,void* args,void*,void*) {
    auto* link=mods::arg<daAlink_c*>(args,0);if(!link)return;
    audit_indexed_resources();
    auto& heap=link->mFaceBckHeap;const auto* b=heap.getBuffer();if(!b||heap.getBufferSize()<32||std::memcmp(b,"J3D1bck1",8))return;
    const unsigned size=be32(b+8);if(size<32||size>heap.getBufferSize()||size>0xC00)return;
    const auto hash=fnv(b,size);if(hash==last_hash||records>=256)return;last_hash=hash;++records;
    const char* name="unknown";const char* state="unknown";
    for(const auto& e:kFacialConsumerFingerprints) {
        if(size==e.shipped_size && hash==e.shipped_hash){name=e.name;state=e.stock_hash==e.shipped_hash?"unchanged":"patched";break;}
        if(size==e.stock_size && hash==e.stock_hash){name=e.name;state="stock";break;}
    }
    char msg[256];std::snprintf(msg,sizeof(msg),"FD face consumer name=%s status=%s basic=%u priority=%u arc=%u requested=%u bytes=%u fnv=%016llx",name,state,unsigned(heap.getIdx()),unsigned(heap.mPriIdx),unsigned(heap.getArcNo()),unsigned(mods::arg<u16>(args,1)),size,static_cast<unsigned long long>(hash));svc_log->info(mod_ctx,msg);
}
}
extern "C" MOD_EXPORT ModResult mod_initialize(ModError* error) {
    auto result=mods::hook::add_post<FaceConsumerAudit>(after_face);
    if(result!=MOD_OK)return mods::set_error(error,result,"Cannot hook facial resource consumer for audit");
    result=mods::hook::add_post<FaceFrameAudit>(after_frame);
    if(result!=MOD_OK){mods::hook::uninstall<FaceConsumerAudit>();return mods::set_error(error,result,"Cannot hook facial evaluation for audit");}
    result=mods::hook::add_post<HandWeaponAudit>(after_items);
    if(result!=MOD_OK){mods::hook::uninstall<FaceConsumerAudit>();mods::hook::uninstall<FaceFrameAudit>();return mods::set_error(error,result,"Cannot hook read-only equipment-state audit");}
    svc_log->info(mod_ctx,"FD read-only facial consumer audit installed");return MOD_OK;
}
extern "C" MOD_EXPORT ModResult mod_update(ModError*) { return MOD_OK; }
extern "C" MOD_EXPORT ModResult mod_shutdown(ModError*) { mods::hook::uninstall<HandWeaponAudit>();mods::hook::uninstall<FaceFrameAudit>();return mods::hook::uninstall<FaceConsumerAudit>(); }
