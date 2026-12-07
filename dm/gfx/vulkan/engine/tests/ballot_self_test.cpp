// 直接调用生产的选票改写并检查合成 SPIR-V：多于 4 条的 ballot(true) 全换成 (1 << (车道号 & 31), 0, 0, 0)，车道号从模块自己的
// SubgroupLocalInvocationId 变量读，缺的常量补上；选票不够多、有别的用法、谓词不是常量 true、没有车道号变量、不是计算模块时原样退回。
// Call the production ballot rewrite on synthetic SPIR-V: more than 4 ballot(true) all become (1 << (lane & 31), 0, 0, 0), the
// lane read from the module's own SubgroupLocalInvocationId variable, with missing constants added; too few ballots, another
// use, a predicate that is not the constant true, no lane-id variable or a module that is not compute come back untouched.
#include "../xbg_spirv_ballot.h"
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
using Module=std::vector<uint32_t>;
void require(bool ok,const char *why){if(!ok)throw std::runtime_error(why);}
void op(Module &m,uint32_t opcode,std::initializer_list<uint32_t> args){m.push_back((uint32_t(args.size()+1)<<16)|opcode);m.insert(m.end(),args);}
enum : uint32_t {tVoid=1,tFn=2,tBool=3,tUint=4,tV4=5,tPtrInU=6,tPtrFnU=7,cTrue=8,c0=9,c1=10,c3=11,c31=12,vLane=13,fMain=14,lEntry=15,vTmp=16,
    vPred=17,First=40,Bound=200};
// ballots：选票条数；extract：每条结果取的字；pred_true：谓词是常量 true；lane：有车道号变量；compute：GLCompute 入口；c31_present：模块里已有常量 31。
// ballots: the number of ballots; extract: the word each result is read from; pred_true: the predicate is the constant true;
// lane: a lane-id variable exists; compute: a GLCompute entry point; c31_present: the module already has the constant 31.
struct Shape{int ballots=8;uint32_t extract=0;bool pred_true=true,lane=true,compute=true,c31_present=true;};
Module module(const Shape &s){
    Module m{0x07230203,0x00010300,0,Bound,0};
    op(m,17,{1});op(m,17,{61});op(m,17,{64});op(m,14,{0,1});
    if(s.lane)op(m,15,{s.compute?5u:4u,fMain,0x6e69616d,0,vLane});else op(m,15,{s.compute?5u:4u,fMain,0x6e69616d,0});
    if(s.compute)op(m,16,{fMain,17,32,1,1});else op(m,16,{fMain,7});
    if(s.lane)op(m,71,{vLane,11,41});
    op(m,19,{tVoid});op(m,33,{tFn,tVoid});op(m,20,{tBool});op(m,21,{tUint,32,0});op(m,23,{tV4,tUint,4});
    op(m,32,{tPtrInU,1,tUint});op(m,32,{tPtrFnU,7,tUint});
    op(m,41,{tBool,cTrue});op(m,43,{tUint,c0,0});op(m,43,{tUint,c1,1});op(m,43,{tUint,c3,3});if(s.c31_present)op(m,43,{tUint,c31,31});
    if(s.lane)op(m,59,{tPtrInU,vLane,1});
    op(m,54,{tVoid,fMain,0,tFn});op(m,248,{lEntry});op(m,59,{tPtrFnU,vTmp,7});
    // 不是常量 true 的谓词：车道号 == 0（没有车道号变量时用常量比较）。
    // A predicate that is not the constant true: lane == 0 (a constant comparison when there is no lane-id variable).
    if(s.lane){op(m,61,{tUint,vPred+1,vLane});op(m,170,{tBool,vPred,vPred+1,c0});}else op(m,170,{tBool,vPred,c1,c0});
    for(int b=0;b<s.ballots;b++){
        const uint32_t r=First+2*uint32_t(b),x=r+1;
        op(m,339,{tV4,r,c3,s.pred_true?uint32_t(cTrue):uint32_t(vPred)});op(m,81,{tUint,x,r,s.extract});op(m,62,{vTmp,x});
    }
    op(m,253,{});op(m,56,{});
    return m;
}
size_t count(const Module &m,uint32_t opcode){size_t c=0;for(size_t i=5;i<m.size();){uint32_t wc=m[i]>>16;if((m[i]&0xffff)==opcode)c++;i+=wc;}return c;}
// 值为 v 的 uint 常量的 id（没有返回 0）。
// The id of the uint constant with value v (0 when there is none).
uint32_t constant(const Module &m,uint32_t v){for(size_t i=5;i<m.size();){uint32_t wc=m[i]>>16;if((m[i]&0xffff)==43 && wc==4 && m[i+1]==tUint && m[i+3]==v)return m[i+2];i+=wc;}return 0;}
size_t find(const Module &m,uint32_t opcode){for(size_t i=5;i<m.size();){uint32_t wc=m[i]>>16;if((m[i]&0xffff)==opcode)return i;i+=wc;}return 0;}

void rewritten(const Shape &s,size_t expect){
    const Module in=module(s);Module out;
    require(xbg_spirv_ballot_self(in.data(),in.size(),out)==expect,"wrong number of ballots replaced");
    require(count(out,339)==0,"a ballot is left");
    require(count(out,80)==expect,"one composite per ballot");
    require(count(out,61)==count(in,61)+expect,"one lane-id load per ballot");
    require(out[3]>=in[3]+3*expect,"bound not raised for the new ids");
    const uint32_t k0=constant(out,0),k1=constant(out,1),k31=constant(out,31);
    require(k0 && k1 && k31,"constants 0, 1 and 31 must exist");
    if(!s.c31_present)require(find(out,43)<find(out,54) && constant(in,31)==0,"the missing constant goes before the first function");
    // 每条：load lane → & 31 → 1 << that → (bit, 0, 0, 0)，结果 id 保持原选票的 id，原来的「取第 0 字」照旧读它。
    // Each one: load lane -> & 31 -> 1 << that -> (bit, 0, 0, 0); the result keeps the ballot's id, which the original "extract
    // word 0" still reads.
    size_t seen=0;
    for(size_t i=5;i<out.size();){
        const uint32_t wc=out[i]>>16,o=out[i]&0xffff;
        if(o==61 && out[i+3]==vLane && i+4+5+5<out.size() && (out[i+4]&0xffff)==199){
            const uint32_t lane=out[i+2];
            const size_t a=i+4,sh=a+5,cc=sh+5;
            require(out[a+3]==lane && out[a+4]==k31,"& 31 of the lane id");
            require((out[sh]&0xffff)==196 && out[sh+3]==k1 && out[sh+4]==out[a+2],"1 << (lane & 31)");
            require((out[cc]&0xffff)==80 && out[cc+1]==tV4 && out[cc+3]==out[sh+2] && out[cc+4]==k0 && out[cc+5]==k0 && out[cc+6]==k0,"(bit, 0, 0, 0)");
            require(out[cc+2]==First+2*uint32_t(seen),"the composite keeps the ballot's result id");
            require((out[cc+7]&0xffff)==81 && out[cc+10]==out[cc+2] && out[cc+11]==0,"the original extract of word 0 follows");
            ++seen;i=cc+7;continue;
        }
        i+=wc;
    }
    require(seen==expect,"every ballot replaced in place");
}
void untouched(const Shape &s,const char *why){
    const Module in=module(s);Module out{1,2,3};
    if(xbg_spirv_ballot_self(in.data(),in.size(),out)!=0 || !out.empty())throw std::runtime_error(why);
}
}

int main(){
    try{
        rewritten(Shape{},8);
        {Shape s;s.ballots=5;rewritten(s,5);}
        {Shape s;s.c31_present=false;rewritten(s,8);}
        {Shape s;s.ballots=4;untouched(s,"4 ballots are within the limit");}
        {Shape s;s.extract=1;untouched(s,"a ballot read through word 1");}
        {Shape s;s.pred_true=false;untouched(s,"a ballot of a predicate that is not the constant true");}
        {Shape s;s.lane=false;untouched(s,"no lane-id variable");}
        {Shape s;s.compute=false;untouched(s,"not a compute module");}
        {Module bad{1,2,3};Module out;require(xbg_spirv_ballot_self(bad.data(),bad.size(),out)==0 && out.empty(),"not SPIR-V");}
    }catch(const std::exception &e){std::cerr<<"FAIL: "<<e.what()<<"\n";return 1;}
    std::cout<<"ballot_self_test: 9 cases pass\n";return 0;
}
