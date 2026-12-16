//+------------------------------------------------------------------+
//|                                        XAUUSD_Trend15_EA.mq5     |
//|  Strategie XAUUSD 15m : EMA 20/50 + filtre RSI + ATR SL/TP       |
//|  Un trade a la fois, sessions Londres/New York uniquement.       |
//+------------------------------------------------------------------+
#property copyright "Strategie XAUUSD 15m"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

input int    InpEmaFast        = 20;     // EMA rapide
input int    InpEmaSlow        = 50;     // EMA lente
input int    InpRsiPeriod      = 14;     // Periode RSI
input double InpRsiBuyMin      = 50.0;   // RSI min achat
input double InpRsiBuyMax      = 70.0;   // RSI max achat
input double InpRsiSellMax     = 50.0;   // RSI max vente
input double InpRsiSellMin     = 30.0;   // RSI min vente
input int    InpAtrPeriod      = 14;     // Periode ATR
input double InpSlAtrMult      = 1.5;    // Stop Loss (x ATR)
input double InpTpAtrMult      = 2.25;   // Take Profit (x ATR)
input int    InpSessionStart   = 7;      // Heure debut session (serveur)
input int    InpSessionEnd     = 20;     // Heure fin session (serveur)
input double InpRiskPercent    = 1.0;    // Risque par trade (% du capital)

CTrade         trade;
int            emaFastHandle;
int            emaSlowHandle;
int            rsiHandle;
int            atrHandle;
datetime       lastSignalBar = 0;

int OnInit()
{
   emaFastHandle = iMA(_Symbol, PERIOD_M15, InpEmaFast, 0, MODE_EMA, PRICE_CLOSE);
   emaSlowHandle = iMA(_Symbol, PERIOD_M15, InpEmaSlow, 0, MODE_EMA, PRICE_CLOSE);
   rsiHandle     = iRSI(_Symbol, PERIOD_M15, InpRsiPeriod, PRICE_CLOSE);
   atrHandle     = iATR(_Symbol, PERIOD_M15, InpAtrPeriod);
   if(emaFastHandle == INVALID_HANDLE || emaSlowHandle == INVALID_HANDLE ||
      rsiHandle == INVALID_HANDLE || atrHandle == INVALID_HANDLE)
   {
      Print("Erreur d'initialisation des indicateurs");
      return INIT_FAILED;
   }
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) {}

bool HasOpenPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      if(PositionGetSymbol(i) == _Symbol)
         return true;
   }
   return false;
}

double CalcLots(double stopDistance)
{
   double riskAmount = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
   double tickValue  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(stopDistance <= 0 || tickValue <= 0 || tickSize <= 0)
      return 0.0;
   double lossPerLot = stopDistance / tickSize * tickValue;
   double lots = riskAmount / lossPerLot;
   double minLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lotStep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   lots = MathFloor(lots / lotStep) * lotStep;
   lots = MathMax(minLot, MathMin(maxLot, lots));
   return NormalizeDouble(lots, 2);
}

void OnTick()
{
   datetime barTime = iTime(_Symbol, PERIOD_M15, 0);
   if(barTime == lastSignalBar)
      return;
   if(HasOpenPosition())
      return;

   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   if(dt.hour < InpSessionStart || dt.hour >= InpSessionEnd)
      return;

   double emaFast[], emaSlow[], rsi[], atr[];
   if(CopyBuffer(emaFastHandle, 0, 1, 1, emaFast) < 1) return;
   if(CopyBuffer(emaSlowHandle, 0, 1, 1, emaSlow) < 1) return;
   if(CopyBuffer(rsiHandle, 0, 1, 1, rsi) < 1) return;
   if(CopyBuffer(atrHandle, 0, 1, 1, atr) < 1) return;

   double closePrev = iClose(_Symbol, PERIOD_M15, 1);
   if(atr[0] <= 0)
      return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   bool upTrend   = (emaFast[0] > emaSlow[0]) && (closePrev > emaFast[0]);
   bool downTrend = (emaFast[0] < emaSlow[0]) && (closePrev < emaFast[0]);

   if(upTrend && rsi[0] >= InpRsiBuyMin && rsi[0] <= InpRsiBuyMax)
   {
      double sl = NormalizeDouble(ask - InpSlAtrMult * atr[0], _Digits);
      double tp = NormalizeDouble(ask + InpTpAtrMult * atr[0], _Digits);
      double lots = CalcLots(ask - sl);
      if(lots > 0 && trade.Buy(lots, _Symbol, ask, sl, tp, "XAUUSD Trend15"))
         lastSignalBar = barTime;
   }
   else if(downTrend && rsi[0] <= InpRsiSellMax && rsi[0] >= InpRsiSellMin)
   {
      double sl = NormalizeDouble(bid + InpSlAtrMult * atr[0], _Digits);
      double tp = NormalizeDouble(bid - InpTpAtrMult * atr[0], _Digits);
      double lots = CalcLots(sl - bid);
      if(lots > 0 && trade.Sell(lots, _Symbol, bid, sl, tp, "XAUUSD Trend15"))
         lastSignalBar = barTime;
   }
}
//+------------------------------------------------------------------+
