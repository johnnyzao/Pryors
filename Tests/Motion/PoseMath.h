// Just enough of the engine's maths to compile the game's own gesture and arm functions outside it.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <functional>
#include <map>
#include <string>
#include <type_traits>
#include <vector>
#pragma warning(disable:4244 4267 4305 4100 4189 4505 4456 4457 4458 4459 4127 4702 4305 4838)
using int16=int16_t;using int32=int32_t;using int64=int64_t;using uint8=uint8_t;using uint16=uint16_t;using uint32=uint32_t;using uint64=uint64_t;using TCHAR=char;using ANSICHAR=char;
#define TEXT(x) x
#define ANSI_TO_TCHAR(x) x
#define UE_LOG(...) do{}while(0)
#define UE_ARRAY_COUNT(a) int(sizeof(a)/sizeof((a)[0]))
#define check(x)
constexpr int32 INDEX_NONE=-1;constexpr double UE_DOUBLE_PI=3.14159265358979323846,UE_DOUBLE_HALF_PI=UE_DOUBLE_PI/2;
struct FQuat;struct FVector;
struct FMath{
 static FQuat QInterpTo(const FQuat&c,const FQuat&t,float dt,float s);static FVector VInterpTo(const FVector&c,const FVector&t,float dt,float s);
 template<class A,class B>static auto Max(A a,B b){using C=std::common_type_t<A,B>;return C(a)>C(b)?C(a):C(b);}
 template<class A,class B>static auto Min(A a,B b){using C=std::common_type_t<A,B>;return C(a)<C(b)?C(a):C(b);}
 template<class A>static A Max3(A a,A b,A c){return Max(Max(a,b),c);}
 template<class A,class B,class C>static auto Clamp(A x,B a,C b){using D=std::common_type_t<A,B,C>;return D(x)<D(a)?D(a):D(x)<D(b)?D(x):D(b);}
 template<class A>static A Abs(A a){return a<0?-a:a;} static double Sqrt(double a){return std::sqrt(a);} template<class A>static A Square(A a){return a*a;}
 static double SmoothStep(double A,double B,double X){if(X<A)return 0;if(X>=B)return 1;const double t=(X-A)/(B-A);return t*t*(3-2*t);}
 template<class T,class U>static T Lerp(const T&a,const T&b,U t){return T(a+(b-a)*t);}
 static void SinCos(double*s,double*c,double a){*s=std::sin(a);*c=std::cos(a);} static double Sin(double a){return std::sin(a);} static double Cos(double a){return std::cos(a);}
 static double Atan2(double a,double b){return std::atan2(a,b);} static double Asin(double a){return std::asin(Clamp(a,-1.,1.));} static double Acos(double a){return std::acos(Clamp(a,-1.,1.));}
 static double Pow(double a,double b){return std::pow(a,b);} static double Exp(double a){return std::exp(a);} static double Fmod(double a,double b){return std::fmod(a,b);}
 static bool IsFinite(double a){return std::isfinite(a);} static double Frac(double a){return a-std::floor(a);}
 static int32 RoundToInt(double a){return int32(std::floor(a+.5));} static int32 FloorToInt(double a){return int32(std::floor(a));} static int32 RandRange(int32 a,int32){return a;}
 static double DegreesToRadians(double a){return a*UE_DOUBLE_PI/180;} static double RadiansToDegrees(double a){return a*180/UE_DOUBLE_PI;}
 static double UnwindDegrees(double a){while(a>180)a-=360;while(a<-180)a+=360;return a;} static double UnwindRadians(double a){while(a>UE_DOUBLE_PI)a-=2*UE_DOUBLE_PI;while(a<-UE_DOUBLE_PI)a+=2*UE_DOUBLE_PI;return a;}
 static double FindDeltaAngleRadians(double a,double b){return UnwindRadians(b-a);}
 template<class V>static double PointDistToSegment(const V&p,const V&a,const V&b){const V d=b-a;const double q=d|d;return (p-(a+d*(q>0?Clamp(((p-a)|d)/q,0.,1.):0.))).Size();}
 static float FInterpTo(float c,float t,float dt,float s){if(s<=0)return t;const float d=t-c;if(d*d<1e-8f)return t;return c+d*Clamp(dt*s,0.f,1.f);}
 static float FInterpConstantTo(float c,float t,float dt,float s){const float d=t-c;if(d*d<1e-8f)return t;const float st=s*dt;return c+Clamp(d,-st,st);}
};
struct FVector;struct FRotator{double Pitch,Yaw,Roll;FRotator(double p=0,double y=0,double r=0):Pitch(p),Yaw(y),Roll(r){}static double NormalizeAxis(double a){return FMath::UnwindDegrees(a);}FVector UnrotateVector(const FVector&v)const;static const FRotator ZeroRotator;};inline const FRotator FRotator::ZeroRotator{0,0,0};
struct FVector2D{double X=0,Y=0;FVector2D(){}FVector2D(double x,double y):X(x),Y(y){}explicit FVector2D(const FVector&v);};
struct FVector{double X=0,Y=0,Z=0;FVector(){}FVector(double x,double y,double z):X(x),Y(y),Z(z){}FVector(const FVector2D&v,double z):X(v.X),Y(v.Y),Z(z){}
 FVector operator+(const FVector&b)const{return{X+b.X,Y+b.Y,Z+b.Z};}FVector operator-(const FVector&b)const{return{X-b.X,Y-b.Y,Z-b.Z};}FVector operator-()const{return{-X,-Y,-Z};}
 FVector operator*(double s)const{return{X*s,Y*s,Z*s};}FVector operator*(const FVector&b)const{return{X*b.X,Y*b.Y,Z*b.Z};}FVector operator/(double s)const{return{X/s,Y/s,Z/s};}FVector&operator+=(const FVector&b){X+=b.X;Y+=b.Y;Z+=b.Z;return*this;}FVector&operator*=(double s){X*=s;Y*=s;Z*=s;return*this;}
 double operator|(const FVector&b)const{return X*b.X+Y*b.Y+Z*b.Z;}FVector operator^(const FVector&b)const{return{Y*b.Z-Z*b.Y,Z*b.X-X*b.Z,X*b.Y-Y*b.X};}
 double Size()const{return std::sqrt(*this|*this);}double SizeSquared()const{return*this|*this;}double Size2D()const{return std::sqrt(X*X+Y*Y);}double SizeSquared2D()const{return X*X+Y*Y;}double Length()const{return Size();}FRotator Rotation()const{return{0,FMath::RadiansToDegrees(std::atan2(Y,X)),0};}
 FVector GetSafeNormal(double=1e-8)const{const double s=Size();return s<1e-4?FVector():*this/s;}FVector GetSafeNormal2D()const{return FVector(X,Y,0).GetSafeNormal();}
 bool IsNearlyZero(double t=1e-4)const{return std::abs(X)<=t&&std::abs(Y)<=t&&std::abs(Z)<=t;}bool Equals(const FVector&b,double t=1e-4)const{return(*this-b).IsNearlyZero(t);}
 FVector GetClampedToMaxSize(double m)const{const double s=Size();return s>m&&s>0?*this*(m/s):*this;}
 static double DotProduct(const FVector&a,const FVector&b){return a|b;}static FVector CrossProduct(const FVector&a,const FVector&b){return a^b;}static double Distance(const FVector&a,const FVector&b){return(a-b).Size();}static double Dist2D(const FVector&a,const FVector&b){return(a-b).Size2D();}
 static FVector VectorPlaneProject(const FVector&v,const FVector&n){return v-n*(v|n);}
 static const FVector ZeroVector,OneVector,UpVector,ForwardVector,RightVector,XAxisVector,YAxisVector,ZAxisVector;};
inline const FVector FVector::ZeroVector{0,0,0},FVector::OneVector{1,1,1},FVector::UpVector{0,0,1},FVector::ForwardVector{1,0,0},FVector::RightVector{0,1,0},FVector::XAxisVector{1,0,0},FVector::YAxisVector{0,1,0},FVector::ZAxisVector{0,0,1};
inline FVector operator*(double s,const FVector&v){return v*s;}
struct FVector3f{float X=0,Y=0,Z=0;operator FVector()const{return{X,Y,Z};}static const FVector3f ZeroVector;};inline const FVector3f FVector3f::ZeroVector{};
struct FQuat{double X=0,Y=0,Z=0,W=1;FQuat(){}FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}FQuat(const FVector&a,double r){const double s=std::sin(r/2);X=a.X*s;Y=a.Y*s;Z=a.Z*s;W=std::cos(r/2);}
 FQuat operator*(const FQuat&b)const{const FQuat&a=*this;return{a.W*b.X+a.X*b.W+a.Y*b.Z-a.Z*b.Y,a.W*b.Y-a.X*b.Z+a.Y*b.W+a.Z*b.X,a.W*b.Z+a.X*b.Y-a.Y*b.X+a.Z*b.W,a.W*b.W-a.X*b.X-a.Y*b.Y-a.Z*b.Z};}
 FQuat operator*(double s)const{return{X*s,Y*s,Z*s,W*s};}FQuat Inverse()const{return{-X,-Y,-Z,W};}double Len()const{return std::sqrt(X*X+Y*Y+Z*Z+W*W);}FQuat GetNormalized()const{const double l=Len();return l<1e-8?FQuat():*this*(1/l);}bool IsNormalized()const{return std::abs(1-Len()*Len())<.01;}
 FVector RotateVector(const FVector&v)const{const FVector q(X,Y,Z),t=(q^v)*2;return v+t*W+(q^t);}FVector UnrotateVector(const FVector&v)const{return Inverse().RotateVector(v);}FVector GetAxisX()const{return RotateVector({1,0,0});}FVector GetAxisY()const{return RotateVector({0,1,0});}FVector GetAxisZ()const{return RotateVector({0,0,1});}
 double Dot(const FQuat&b)const{return X*b.X+Y*b.Y+Z*b.Z+W*b.W;}double AngularDistance(const FQuat&b)const{const double d=Dot(b);return std::acos(FMath::Clamp(2*d*d-1,-1.,1.));}
 bool Equals(const FQuat&b,double t)const{const auto Near=[&](double s){return std::abs(X-s*b.X)<=t&&std::abs(Y-s*b.Y)<=t&&std::abs(Z-s*b.Z)<=t&&std::abs(W-s*b.W)<=t;};return Near(1)||Near(-1);}
 bool IsIdentity(double t)const{return std::abs(X)<=t&&std::abs(Y)<=t&&std::abs(Z)<=t&&std::abs(std::abs(W)-1)<=t;}
 double GetAngle()const{return 2*std::acos(FMath::Clamp(W,-1.,1.));}FVector ToRotationVector()const{FVector v(X,Y,Z);const double s=v.Size();if(s<1e-8)return v*2;return v/s*(2*std::atan2(s,W));}
 void ToSwingTwist(const FVector&A,FQuat&Sw,FQuat&Tw)const{const FVector P=A*(A|FVector(X,Y,Z));Tw=FQuat(P.X,P.Y,P.Z,W);if(Tw.Len()<1e-4)Tw=FQuat();else Tw=Tw.GetNormalized();Sw=*this*Tw.Inverse();}
 static FQuat Slerp(const FQuat&a,FQuat b,double t){double d=a.Dot(b);if(d<0){b=b*-1;d=-d;}double x,y;if(d>.9999){x=1-t;y=t;}else{const double o=std::acos(d),s=std::sin(o);x=std::sin((1-t)*o)/s;y=std::sin(t*o)/s;}return FQuat(a.X*x+b.X*y,a.Y*x+b.Y*y,a.Z*x+b.Z*y,a.W*x+b.W*y).GetNormalized();}
 static FQuat Between(const FVector&a,const FVector&b,double n){double w=n+(a|b);if(w>=1e-6*n){const FVector c=a^b;return FQuat(c.X,c.Y,c.Z,w).GetNormalized();}return(std::abs(a.X)>std::abs(a.Y)?FQuat(-a.Z,0,a.X,0):FQuat(0,-a.Z,a.Y,0)).GetNormalized();}
 void EnforceShortestArcWith(const FQuat&o){if(Dot(o)<0)*this=*this*-1;}
 static FQuat FindBetweenNormals(const FVector&a,const FVector&b){return Between(a,b,1);}static FQuat FindBetweenVectors(const FVector&a,const FVector&b){return Between(a,b,std::sqrt((a|a)*(b|b)));}static FQuat FindBetween(const FVector&a,const FVector&b){return FindBetweenVectors(a,b);}
 static const FQuat Identity;};
inline const FQuat FQuat::Identity{};
inline FQuat FMath::QInterpTo(const FQuat&c,const FQuat&t,float dt,float s){return s<=0||c.Equals(t,1e-4)?t:FQuat::Slerp(c,t,Clamp(s*dt,0.f,1.f));}
inline FVector FMath::VInterpTo(const FVector&c,const FVector&t,float dt,float s){return s<=0||(t-c).SizeSquared()<1e-8?t:c+(t-c)*Clamp(s*dt,0.f,1.f);}
inline FVector2D::FVector2D(const FVector&v):X(v.X),Y(v.Y){}
inline FVector FRotator::UnrotateVector(const FVector&v)const{return FQuat(FVector(0,0,1),FMath::DegreesToRadians(Yaw)).UnrotateVector(v);}
struct FRotationMatrix{FVector X,Y,Z;FQuat ToQuat()const{const double m[3][3]={{X.X,Y.X,Z.X},{X.Y,Y.Y,Z.Y},{X.Z,Y.Z,Z.Z}},t=m[0][0]+m[1][1]+m[2][2];double q[4];if(t>0){const double s=std::sqrt(t+1)*2;return{(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s,s/4};}int i=m[0][0]>m[1][1]&&m[0][0]>m[2][2]?0:m[1][1]>m[2][2]?1:2,j=(i+1)%3,k=(i+2)%3;const double s=std::sqrt(1+m[i][i]-m[j][j]-m[k][k])*2;q[3]=(m[k][j]-m[j][k])/s;q[i]=s/4;q[j]=(m[j][i]+m[i][j])/s;q[k]=(m[k][i]+m[i][k])/s;return{q[0],q[1],q[2],q[3]};}
 static FRotationMatrix MakeFromXZ(const FVector&x,const FVector&z){FRotationMatrix r;r.X=x.GetSafeNormal();r.Y=(z.GetSafeNormal()^r.X).GetSafeNormal();r.Z=r.X^r.Y;return r;}};
namespace EAxis{enum Type{None,X,Y,Z};}
struct FTransform{FQuat Q;FVector T;FTransform(){}FTransform(const FQuat&q,const FVector&t=FVector()):Q(q),T(t){}explicit FTransform(const FVector&t):T(t){}FTransform(const FQuat&q,const FVector&t,const FVector&):Q(q),T(t){}FTransform(const FRotator&r,const FVector&t=FVector()):Q(FVector(0,0,1),FMath::DegreesToRadians(r.Yaw)),T(t){}
 FVector GetLocation()const{return T;}FVector GetTranslation()const{return T;}FQuat GetRotation()const{return Q;}void SetLocation(const FVector&t){T=t;}void SetTranslation(const FVector&t){T=t;}void SetRotation(const FQuat&q){Q=q;}void SetScale3D(const FVector&){}FVector GetScale3D()const{return FVector::OneVector;}void AddToTranslation(const FVector&v){T+=v;}void NormalizeRotation(){Q=Q.GetNormalized();}
 FTransform operator*(const FTransform&b)const{return{b.Q*Q,b.Q.RotateVector(T)+b.T};}FTransform Inverse()const{return{Q.Inverse(),Q.UnrotateVector(-T)};}FTransform GetRelativeTransform(const FTransform&b)const{return*this*b.Inverse();}
 FVector TransformPosition(const FVector&v)const{return Q.RotateVector(v)+T;}FVector TransformPositionNoScale(const FVector&v)const{return TransformPosition(v);}FVector InverseTransformPosition(const FVector&v)const{return Q.UnrotateVector(v-T);}FVector InverseTransformPositionNoScale(const FVector&v)const{return InverseTransformPosition(v);}
 FVector TransformVectorNoScale(const FVector&v)const{return Q.RotateVector(v);}FVector InverseTransformVectorNoScale(const FVector&v)const{return Q.UnrotateVector(v);}FVector GetUnitAxis(EAxis::Type a)const{return Q.RotateVector(a==EAxis::X?FVector(1,0,0):a==EAxis::Y?FVector(0,1,0):FVector(0,0,1));}
 void Blend(const FTransform&a,const FTransform&b,double t){const double s=a.Q.Dot(b.Q)<0?-1:1;const FTransform A=a,B=b;Q=FQuat(A.Q.X*(1-t)+s*B.Q.X*t,A.Q.Y*(1-t)+s*B.Q.Y*t,A.Q.Z*(1-t)+s*B.Q.Z*t,A.Q.W*(1-t)+s*B.Q.W*t).GetNormalized();T=A.T+(B.T-A.T)*t;}
 static const FTransform Identity;};
inline const FTransform FTransform::Identity{};
struct FName{std::string S;FName(){}FName(const char*s):S(s){}FName(const std::string&s):S(s){}bool operator==(const FName&b)const{return S==b.S;}bool operator!=(const FName&b)const{return S!=b.S;}bool operator<(const FName&b)const{return S<b.S;}};
struct FString:std::string{using std::string::string;FString(const std::string&s):std::string(s){}FString(const char*s):std::string(s){}const char*operator*()const{return c_str();}bool EndsWith(const char*e)const{const size_t n=strlen(e);return size()>=n&&!compare(size()-n,n,e);}FString LeftChop(int n)const{return substr(0,size()-n);}FString operator/(const char*b)const{return FString(std::string(*this)+"/"+b);}FString operator+(const char*b)const{return FString(std::string(*this)+b);}};
template<int N>struct TInlineAllocator{};struct FDefault{};
template<class T,class A=FDefault>struct TArray:std::vector<T>{using V=std::vector<T>;using V::V;int32 Num()const{return int32(V::size());}int32 Add(const T&x){V::push_back(x);return Num()-1;}T&AddDefaulted_GetRef(){V::emplace_back();return V::back();}void SetNum(int32 n){V::resize(n);}void SetNumUninitialized(int32 n){V::resize(n);}T*GetData(){return V::data();}const T*GetData()const{return V::data();}void Init(const T&x,int32 n){V::assign(n,x);}template<class B>void Append(const TArray<T,B>&b){V::insert(V::end(),b.begin(),b.end());}bool IsValidIndex(int32 i)const{return i>=0&&i<Num();}template<class K>int32 IndexOfByKey(const K&k)const{for(int32 i=0;i<Num();++i)if((*this)[i]==k)return i;return-1;}void Reset(){V::clear();}void Insert(const T&x,int32 i){V::insert(V::begin()+i,x);}bool IsEmpty()const{return V::empty();}bool Contains(const T&x)const{return std::find(V::begin(),V::end(),x)!=V::end();}template<class...U>void Emplace(U&&...x){V::push_back(T{std::forward<U>(x)...});}};
template<class T>struct TArrayView{T*D=nullptr;int32 N=0;TArrayView(){}TArrayView(T*d,int32 n):D(d),N(n){}template<class U,int M>TArrayView(const U(&a)[M]):D(a),N(M){}template<class U,class A>TArrayView(TArray<U,A>&a):D(a.data()),N(a.Num()){}template<class U,class A>TArrayView(const TArray<U,A>&a):D(a.data()),N(a.Num()){}template<class U>TArrayView(const TArrayView<U>&a):D(a.D),N(a.N){}int32 Num()const{return N;}T&operator[](int32 i)const{return D[i];}bool IsValidIndex(int32 i)const{return i>=0&&i<N;}T*GetData()const{return D;}T*begin()const{return D;}T*end()const{return D+N;}};
template<class T>using TConstArrayView=TArrayView<const T>;
template<class T,int N>TConstArrayView<T>MakeArrayView(const T(&a)[N]){return{a,N};}
struct FReferenceSkeleton{TArray<FName>Names;TArray<int32>Par;TArray<FTransform>Bind;std::map<std::string,int32>Map;int32 FindBoneIndex(const FName&n)const{auto i=Map.find(n.S);return i==Map.end()?-1:i->second;}int32 GetParentIndex(int32 i)const{return Par[i];}const TArray<FTransform>&GetRefBonePose()const{return Bind;}FName GetBoneName(int32 i)const{return Names[i];}int32 GetNum()const{return Names.Num();}bool BoneIsChildOf(int32 c,int32 p)const{for(c=Par[c];c>=0;c=Par[c])if(c==p)return true;return false;}};
struct FAnimationRuntime{static FTransform GetComponentSpaceTransformRefPose(const FReferenceSkeleton&r,int32 i){FTransform t=r.Bind[i];for(int32 p=r.Par[i];p>=0;p=r.Par[p])t=t*r.Bind[p];return t;}};
struct USkeletalMesh{FReferenceSkeleton R;const FReferenceSkeleton&GetRefSkeleton()const{return R;}std::string GetName()const{return"m";}};
template<class T>struct TWeakObjectPtr{T*P=nullptr;TWeakObjectPtr(){}TWeakObjectPtr(T*p):P(p){}T*Get()const{return P;}bool IsValid()const{return P;}};
template<class T,class U>T*Cast(U*u){return static_cast<T*>(u);}template<class T,class U>const T*Cast(const U*u){return static_cast<const T*>(u);}template<class T,class U>T*CastChecked(U*u){return static_cast<T*>(u);}
struct FMemory{static int Memcmp(const void*a,const void*b,size_t n){return memcmp(a,b,n);}};
struct FPaths{static FString ProjectContentDir(){return PRYORS_CONTENT;}};
struct FFileHelper{static bool LoadFileToArray(TArray<uint8>&o,const char*p){std::ifstream f(p,std::ios::binary);if(!f)return false;o.assign(std::istreambuf_iterator<char>(f),{});return true;}};
struct FMemoryReader{const TArray<uint8>&B;int64 At=0;bool E=false;FMemoryReader(const TArray<uint8>&b):B(b){}void Serialize(void*p,int64 n){if(At+n>B.Num()){E=true;return;}memcpy(p,B.data()+At,n);At+=n;}bool IsError()const{return E;}int64 TotalSize()const{return B.Num();}int64 Tell()const{return At;}bool AtEnd()const{return At>=B.Num();}template<class T>FMemoryReader&operator<<(T&x){Serialize(&x,sizeof x);return*this;}};

namespace PryorsTrialFit{constexpr int32 T45=10,G200=12;inline bool LongStock(int32 D){return D>=10;}}
