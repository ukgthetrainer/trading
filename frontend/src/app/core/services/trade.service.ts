import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface TradeRequest {
  metalType: 'GOLD' | 'SILVER';
  tradeType: 'BUY' | 'SELL';
  inputMode: 'AMOUNT' | 'GRAMS';
  inputValue: number;
  pricePerGram: number;
  estimatedGrams: number;
  totalAmount: number;
}

export interface TradeResponse {
  transactionId: string;
  status: 'SUCCESS' | 'PENDING' | 'FAILED';
  metalType: string;
  tradeType: string;
  grams: number;
  totalAmount: number;
  pricePerGram: number;
  createdAt: Date;
  vaultReceipt: string;
}

export interface HoldingInfo {
  metalType: string;
  grams: number;
  currentValue: number;
  avgBuyPrice: number;
  pnl: number;
  pnlPercent: number;
}

@Injectable({ providedIn: 'root' })
export class TradeService {

  private readonly apiUrl = `${environment.apiBaseUrl}/api/v1/trades`;

  constructor(private http: HttpClient) {}

  executeTrade(request: TradeRequest): Observable<TradeResponse> {
    return this.http.post<TradeResponse>(`${this.apiUrl}/execute`, request);
  }

  getHoldings(metalType: 'GOLD' | 'SILVER'): Observable<HoldingInfo> {
    return this.http.get<HoldingInfo>(`${this.apiUrl}/holdings/${metalType.toLowerCase()}`);
  }

  getAllHoldings(): Observable<HoldingInfo[]> {
    return this.http.get<HoldingInfo[]>(`${this.apiUrl}/holdings`);
  }

  getTransactionHistory(page = 0, size = 20, metalType?: string): Observable<any> {
    const params: any = { page, size };
    if (metalType) params.metalType = metalType;
    return this.http.get(`${this.apiUrl}/history`, { params });
  }

  getTransactionById(id: string): Observable<TradeResponse> {
    return this.http.get<TradeResponse>(`${this.apiUrl}/${id}`);
  }
}
