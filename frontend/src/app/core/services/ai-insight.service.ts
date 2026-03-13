import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface AIInsight {
  message: string;
  sentiment: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
  confidence: number;
  metalType: string;
  generatedAt: Date;
  sources: string[];
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  citations?: string[];
}

export interface MarketAnalysis {
  goldOutlook: string;
  silverOutlook: string;
  globalFactors: string[];
  technicalAnalysis: string;
  recommendation: 'BUY' | 'HOLD' | 'SELL';
  riskLevel: 'LOW' | 'MEDIUM' | 'HIGH';
}

@Injectable({ providedIn: 'root' })
export class AiInsightService {

  // Python AI middleware endpoint
  private readonly middlewareUrl = `${environment.middlewareBaseUrl}/api/v1/ai`;

  constructor(private http: HttpClient) {}

  getDailyInsight(): Observable<AIInsight> {
    return this.http.get<AIInsight>(`${this.middlewareUrl}/daily-insight`);
  }

  getMarketAnalysis(): Observable<MarketAnalysis> {
    return this.http.get<MarketAnalysis>(`${this.middlewareUrl}/market-analysis`);
  }

  chat(messages: ChatMessage[], userMessage: string): Observable<ChatMessage> {
    return this.http.post<ChatMessage>(`${this.middlewareUrl}/chat`, {
      messages,
      userMessage,
      context: 'gold_silver_trading'
    });
  }

  getPricePrediction(metalType: 'GOLD' | 'SILVER', horizon: '1D' | '1W' | '1M'): Observable<any> {
    return this.http.get(`${this.middlewareUrl}/predict/${metalType.toLowerCase()}`, {
      params: { horizon }
    });
  }

  getSentimentAnalysis(): Observable<any> {
    return this.http.get(`${this.middlewareUrl}/sentiment`);
  }

  getPersonalizedRecommendation(portfolio: any): Observable<any> {
    return this.http.post(`${this.middlewareUrl}/recommend`, { portfolio });
  }
}
