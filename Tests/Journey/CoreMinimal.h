#pragma once
// Standalone adapter for the value types used by the pure game rules.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <functional>
#include <cstdarg>
#include <cstdio>
#include <string>
#include <vector>
#define USTRUCT()
#define GENERATED_BODY()
#define UPROPERTY()
#define UE_ARRAY_COUNT(x) std::size(x)
#define TEXT(x) x
#define UTF8_TO_TCHAR(x) (x)
#define MoveTemp(x) std::move(x)
using uint8=uint8_t;
using uint32=uint32_t; using uint64=std::uint64_t;
using int32=int32_t;
using int64=int64_t;
using TCHAR=char;
enum class ESearchCase { CaseSensitive };
struct FString:std::string
{
    using std::string::string;
    FString(const std::string& value):std::string(value){}
    const char* operator*() const {return c_str();}
    bool Equals(const FString& other,ESearchCase) const {return *this==other;}
    bool Split(const char* separator,FString* a,FString* b) const
    {
        auto pos=find(separator);
        if(pos==npos) return false;
        *a=substr(0,pos);
        *b=substr(pos+std::strlen(separator));
        return true;
    }
    int Len() const {return int(size());}
    bool IsEmpty() const {return empty();}
    void Reset(){clear();}
    static FString FromInt(int n){return FString(std::to_string(n).c_str());}
    bool StartsWith(const char* prefix,ESearchCase) const { return starts_with(prefix); }
    FString Mid(int at) const { return substr(size_t(at)); }
    FString Mid(int at,int count) const { return FString(substr(size_t(at),size_t(count))); }
    static FString Printf(const char* format,...)
    {
        char buffer[256]; va_list args; va_start(args,format);
        std::vsnprintf(buffer,sizeof(buffer),format,args); va_end(args); return FString(buffer);
    }
    void AppendInt(int n){append(std::to_string(n));}
    void AppendChar(char c){push_back(c);}
};
struct FVector
{
    double X=0,Y=0,Z=0;
    FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    static double DistSquared(const FVector& a,const FVector& b)
    { const double x=a.X-b.X,y=a.Y-b.Y,z=a.Z-b.Z; return x*x+y*y+z*z; }
};
namespace FParse { inline int HexNumber(const char* text) { return int(std::strtol(text,nullptr,16)); } }
class UObject;
class UWorld;
class AActor;
template<class T> struct TWeakObjectPtr {};
constexpr int INDEX_NONE=-1;
constexpr int32 MAX_int32=INT32_MAX;
namespace FCString { inline auto Strcmp=std::strcmp; }
namespace FMath {
template<class T> T Clamp(T x,T a,T b){return std::clamp(x,a,b);}
template<class T> T Min3(T a,T b,T c){return std::min({a,b,c});}
template<class T> T Min(T a,T b){return std::min(a,b);}
template<class T> T Max(T a,T b){return std::max(a,b);}
}
template<class T> using TFunctionRef=std::function<T>;
template<class T> struct TArray:std::vector<T>
{
    using std::vector<T>::vector;
    int Num() const {return int(this->size());}
    template<class F> int RemoveAll(F Match) {return int(std::erase_if(*this,Match));}
    bool IsEmpty() const {return this->empty();}
    bool IsValidIndex(int i) const {return i>=0 && i<Num();}
    int Add(T item){this->push_back(item);return Num()-1;}
    T& Add_GetRef(){this->emplace_back();return this->back();}
    T& Add_GetRef(const T& item){this->push_back(item);return this->back();}
    T& Add_GetRef(T&& item){this->push_back(std::move(item));return this->back();}
    void RemoveAt(int i){this->erase(this->begin()+i);}
    template<class F> void StableSort(F f) { std::stable_sort(this->begin(),this->end(),f); }
    template<class F> TArray FilterByPredicate(F f) const { TArray Out; for(const auto& V:*this) if(f(V)) Out.Add(V); return Out; }
    void Reset(){this->clear();}
    void SetNumZeroed(int n){this->resize(n);}
    template<class P> int IndexOfByPredicate(P p) const {
        for(int i=0;i<Num();++i) if(p((*this)[i])) return i;
        return INDEX_NONE;
    }
    int IndexOfByKey(const T& t) const {return IndexOfByPredicate([&](auto& v){return t==v;});}
    template<class P> bool ContainsByPredicate(P p) const {return IndexOfByPredicate(p)!=INDEX_NONE;}
    template<class P> const T* FindByPredicate(P p) const {
        int i=IndexOfByPredicate(p);
        return i==INDEX_NONE ? nullptr : &(*this)[i];
    }
    template<class P> T* FindByPredicate(P p) {
        int i=IndexOfByPredicate(p);
        return i==INDEX_NONE ? nullptr : &(*this)[i];
    }
};
