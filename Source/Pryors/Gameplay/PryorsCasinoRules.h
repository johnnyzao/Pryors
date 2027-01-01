#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>

// The sums of the house: bets on a fight, roulette and blackjack. Amounts are whole credits of the game.
// No engine types here, so Tests/casino.py compiles this header alone. Only the server may draw or settle.
namespace PryorsCasino
{
    using Money=std::int64_t;

    // An even draw from 0 to Count-1. Roll returns 32 random bits.
    template <class TRoll> std::uint32_t Draw(TRoll&& Roll,std::uint32_t Count)
    {
        const std::uint32_t Limit=UINT32_MAX-UINT32_MAX%Count;
        std::uint32_t Value;
        do Value=std::uint32_t(Roll()); while (Value>=Limit);
        return Value%Count;
    }

    // Bets on a fight. The odds move with the money. The house opens each side with a float, so a single bet
    // already has odds and somebody to pay it. In one fight the house never loses more than its two floats.
    struct FFightBook
    {
        static constexpr Money Float=500,Smallest=50,Largest=2500;
        static constexpr int CutPercent=5;
        static constexpr std::array<int,5> Chips={50,100,500,1000,2500};
        static bool Offered(Money Stake) { return std::find(Chips.begin(),Chips.end(),Stake)!=Chips.end(); }
        static constexpr Money Limit=2000000000,Reserve=1000000;
        struct FBet { int Who=0,Side=0; Money Stake=0,Room=0; };
        std::vector<FBet> Bets;
        bool bOpen=true;

        Money Side(int I) const
        {
            Money Sum=Float;
            for (const auto& B : Bets) if (B.Side==I) Sum+=B.Stake;
            return Sum;
        }
        // What one side pays for a stake that is already in the book, stake included.
        Money Pays(int I,Money Stake) const { return (Side(0)+Side(1))*(100-CutPercent)*Stake/(100*Side(I)); }
        // One bet each, never on both sides and never by a fighter or their people (the caller knows who they are).
        bool Place(int Who,int I,Money Stake,Money Balance,bool bInvolved)
        {
            if (!bOpen || bInvolved || I<0 || I>1 || !Offered(Stake) || Stake>Balance) return false;
            for (const auto& B : Bets) if (B.Who==Who) return false;
            // Later stakes can raise every earlier prize. Allow for refills up to the buying ceiling.
            Bets.push_back({Who,I,Stake,Limit-std::max(Balance,Limit-Reserve)+Stake});
            const Money Pools[2]={Side(0),Side(1)};
            for (const auto& Bet : Bets)
                if ((Pools[0]+Pools[1])*(100-CutPercent)*Bet.Stake/(100*Pools[Bet.Side])>Bet.Room)
                { Bets.pop_back(); return false; }
            return true;
        }
        // Winner -1 is a fight that did not finish: everybody gets the stake back.
        Money Return(const FBet& B,int Winner) const { return Winner<0 ? B.Stake : B.Side==Winner ? std::max(B.Stake,Pays(B.Side,B.Stake)) : 0; }
    };

    // A copy is committed as a single server snapshot. Pending is refundable until
    // the whole book settles. A second settlement cannot spend the same holds.
    struct FFightWallet
    {
        Money Notes=0,Chips=0,Pending=0;
        int Pick=-1;
        static constexpr Money Limit=FFightBook::Limit;
        Money Delivered=0;
        int Revision=0;
        void Recover(Money Pack)
        {
            Notes+=std::min(Delivered,Pack);
            Delivered=0;
        }
        bool Hold(int I,Money Value)
        {
            if (Pending || I<0 || I>1 || !FFightBook::Offered(Value) || Value>Chips) return false;
            Chips-=Value;
            Pending=Value;
            Pick=I;
            return true;
        }
        bool Pay(Money Value)
        {
            if (!Pending || Value<0 || Value>Limit-Chips) return false;
            Chips+=Value;
            Pending=0;
            Pick=-1;
            return true;
        }
        Money Exchangeable(Money Available) const
        {
            const Money Room=Limit-FFightBook::Reserve-Chips-Pending;
            const Money Sum=std::max<Money>(0,std::min<Money>({50000,Notes+Available,Room}));
            return Sum-Sum%50;
        }
        bool Change(Money Buy,Money Available,Money& Used,bool ToPack=false,int Expected=0)
        {
            Used=0;
            if (Expected!=Revision || !Buy || (Buy%50 && Buy!=-Chips) || Buy>50000 || Buy< -50000 ||
                Buy>Notes+Available || Chips+Buy<0 || (ToPack && Buy>=0) ||
                (Buy>0 && Chips+Buy+Pending>Limit-FFightBook::Reserve) || (Buy<0 && Notes+Delivered-Buy>Limit)) return false;
            Revision=Revision==2147483647 ? 1 : Revision+1;
            if (ToPack) Delivered-=Buy;
            Used=std::max<Money>(Buy-Notes,0);
            if (!ToPack) Notes+=Used-Buy;
            Chips+=Buy;
            return true;
        }
    };

    // Roulette with a single zero.
    namespace Roulette
    {
        constexpr int Pockets=37;
        enum class EBet : std::uint8_t { Number, Split, Street, Corner, Line, Column, Dozen, Red, Black, Even, Odd, Low, High };
        struct FBet { EBet Kind; int At; Money Stake; };

        constexpr bool IsRed(int N)
        {
            // Down each half of the board the colours alternate and swap at 11 and 29.
            return N>0 && ((N<=10 || (N>=19 && N<=28)) ? N%2==1 : N%2==0);
        }
        // At is the lowest number of the bet. A split across the row uses At, one down the column uses -At.
        constexpr bool Valid(const FBet& B)
        {
            const int N=B.At,Col=(N-1)%3;
            switch (B.Kind)
            {
            case EBet::Number: return N>=0 && N<=36;
            case EBet::Split: return N>0 ? N<=35 && Col<2 : N<0 && -N<=33;
            case EBet::Street: return N>=1 && N<=34 && Col==0;
            case EBet::Corner: return N>=1 && N<=32 && Col<2;
            case EBet::Line: return N>=1 && N<=31 && Col==0;
            case EBet::Column: case EBet::Dozen: return N>=0 && N<=2;
            default: return N==0;
            }
        }
        constexpr bool Wins(const FBet& B,int Pocket)
        {
            const int N=Pocket,A=B.At;
            if (B.Kind==EBet::Number) return N==A;
            if (N==0) return false;
            switch (B.Kind)
            {
            case EBet::Split: return A>0 ? N==A || N==A+1 : N==-A || N==-A+3;
            case EBet::Street: return N>=A && N<A+3;
            case EBet::Corner: return N==A || N==A+1 || N==A+3 || N==A+4;
            case EBet::Line: return N>=A && N<A+6;
            case EBet::Column: return (N-1)%3==A;
            case EBet::Dozen: return (N-1)/12==A;
            case EBet::Red: return IsRed(N);
            case EBet::Black: return !IsRed(N);
            case EBet::Even: return N%2==0;
            case EBet::Odd: return N%2==1;
            case EBet::Low: return N<=18;
            case EBet::High: return N>18;
            default: return false;
            }
        }
        constexpr int Pays(EBet Kind)
        {
            constexpr int Table[]={35,17,11,8,5,2,2,1,1,1,1,1,1};
            return Table[int(Kind)];
        }
        constexpr Money Return(const FBet& B,int Pocket) { return Wins(B,Pocket) ? B.Stake*(Pays(B.Kind)+1) : 0; }
    }

    // Six decks, the house stands on every 17, blackjack pays 3 to 2, double on any two cards, one split.
    namespace Blackjack
    {
        constexpr int Decks=6;
        // A card is 0 to 51: rank is Card%13, ace first.
        constexpr int Value(int Card) { return std::min(Card%13+1,10); }

        struct FHand
        {
            std::vector<int> Cards;
            Money Stake=0;
            bool bDone=false,bSplit=false,bDoubled=false;
            int Total() const
            {
                int Sum=0; bool bAce=false;
                for (int C : Cards) { Sum+=Value(C); bAce|=C%13==0; }
                return bAce && Sum<=11 ? Sum+10 : Sum;
            }
            bool Soft() const
            {
                int Sum=0; bool bAce=false;
                for (int C : Cards) { Sum+=Value(C); bAce|=C%13==0; }
                return bAce && Sum<=11;
            }
            bool Bust() const { return Total()>21; }
            bool Natural() const { return !bSplit && Cards.size()==2 && Total()==21; }
        };

        struct FShoe
        {
            std::vector<int> Cards;
            template <class TRoll> void Shuffle(TRoll&& Roll)
            {
                Cards.clear();
                for (int D=0;D<Decks;++D) for (int C=0;C<52;++C) Cards.push_back(C);
                for (std::size_t I=Cards.size();I>1;--I) std::swap(Cards[I-1],Cards[Draw(Roll,std::uint32_t(I))]);
            }
            // Shuffled again with a quarter left, always between two rounds.
            bool Low() const { return Cards.size()<Decks*52/4; }
            int Take() { const int C=Cards.back(); Cards.pop_back(); return C; }
        };

        struct FRound
        {
            std::vector<FHand> Hands;
            FHand House;
            std::size_t Turn=0;
            bool bSettled=false;

            void Deal(FShoe& Shoe,Money Stake)
            {
                Hands.assign(1,{});
                Hands[0].Stake=Stake;
                House={};
                Turn=0;
                bSettled=false;
                for (int I=0;I<2;++I) { Hands[0].Cards.push_back(Shoe.Take()); House.Cards.push_back(Shoe.Take()); }
                if (Hands[0].Natural() || House.Natural()) { Hands[0].bDone=true; Next(Shoe); }
            }
            FHand* Playing() { return !bSettled && Turn<Hands.size() ? &Hands[Turn] : nullptr; }
            bool Hit(FShoe& Shoe)
            {
                auto* H=Playing();
                if (!H) return false;
                H->Cards.push_back(Shoe.Take());
                if (H->Total()>=21) { H->bDone=true; Next(Shoe); }
                return true;
            }
            bool Stand(FShoe& Shoe)
            {
                auto* H=Playing();
                if (!H) return false;
                H->bDone=true;
                Next(Shoe);
                return true;
            }
            // Doubling and splitting ask for the same stake again. The caller takes it only when this is true.
            bool CanDouble(Money Balance) { auto* H=Playing(); return H && H->Cards.size()==2 && Balance>=H->Stake; }
            bool Double(FShoe& Shoe,Money Balance)
            {
                if (!CanDouble(Balance)) return false;
                auto* H=Playing();
                H->Stake*=2;
                H->bDoubled=H->bDone=true;
                H->Cards.push_back(Shoe.Take());
                Next(Shoe);
                return true;
            }
            bool CanSplit(Money Balance)
            {
                auto* H=Playing();
                return H && Hands.size()==1 && H->Cards.size()==2 && Value(H->Cards[0])==Value(H->Cards[1]) && Balance>=H->Stake;
            }
            bool Split(FShoe& Shoe,Money Balance)
            {
                if (!CanSplit(Balance)) return false;
                FHand Other;
                Other.Stake=Hands[0].Stake;
                Other.bSplit=Hands[0].bSplit=true;
                Other.Cards.push_back(Hands[0].Cards.back());
                Hands[0].Cards.pop_back();
                Hands[0].Cards.push_back(Shoe.Take());
                Other.Cards.push_back(Shoe.Take());
                // Split aces take one card each.
                const bool bAces=Hands[0].Cards[0]%13==0;
                Hands.push_back(Other);
                for (auto& H : Hands) H.bDone=bAces || H.Total()==21;
                Next(Shoe);
                return true;
            }
            // Everything that comes back to the player, stake included.
            Money Return() const
            {
                if (!bSettled) return 0;
                Money Sum=0;
                for (const auto& H : Hands)
                {
                    if (H.Bust()) continue;
                    if (H.Natural() && !House.Natural()) { Sum+=H.Stake+H.Stake*3/2; continue; }
                    if (House.Natural() && !H.Natural()) continue;
                    if (House.Bust() || H.Total()>House.Total()) Sum+=H.Stake*2;
                    else if (H.Total()==House.Total()) Sum+=H.Stake;
                }
                return Sum;
            }

        private:
            void Next(FShoe& Shoe)
            {
                while (Turn<Hands.size() && Hands[Turn].bDone) ++Turn;
                if (Turn<Hands.size()) return;
                // The house draws only against a hand that can still win.
                const bool bLive=std::any_of(Hands.begin(),Hands.end(),[](const FHand& H){ return !H.Bust() && !H.Natural(); });
                if (bLive && !House.Natural()) while (House.Total()<17) House.Cards.push_back(Shoe.Take());
                bSettled=true;
            }
        };
    }
}
