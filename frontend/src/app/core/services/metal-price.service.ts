import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { MetalPrice } from '../../modules/dashboard/dashboard.component';

@Injectable({ providedIn: 'root' })
export class MetalPriceService {

  private readonly apiUrl = `${environment.apiBaseUrl}/api/v1/prices`;

  constructor(private http: HttpClient) {}

  getLivePrices(): Observable<MetalPrice[]> {
    return this.http.get<MetalPrice[]>(`${this.apiUrl}/live`).pipe(
      catchError(error => {
        console.error('Live prices error:', error);
        return of(this.getMockPrices());
      })
    );
  }

  getPrice(metalType: 'GOLD' | 'SILVER'): Observable<MetalPrice> {
    return this.http.get<MetalPrice>(`${this.apiUrl}/live/${metalType.toLowerCase()}`).pipe(
      catchError(() => of(this.getMockPrices().find(p => p.symbol === metalType)!))
    );
  }

  getPriceHistory(metalType: 'GOLD' | 'SILVER', period: '1D' | '1W' | '1M' | '3M' | '1Y'): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/history/${metalType.toLowerCase()}`, {
      params: { period }
    });
  }

  private getMockPrices(): MetalPrice[] {
    return [
      {
        symbol: 'GOLD',
        price: 6245.50,
        change: 45.20,
        changePercent: 0.73,
        high24h: 6280.00,
        low24h: 6190.00,
        volume: 125000,
        lastUpdated: new Date()
      },
      {
        symbol: 'SILVER',
        price: 75.30,
        change: -0.85,
        changePercent: -1.12,
        high24h: 77.00,
        low24h: 74.50,
        volume: 890000,
        lastUpdated: new Date()
      }
    ];
  }
}
