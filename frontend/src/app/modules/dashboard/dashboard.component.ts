import { Component, OnInit, OnDestroy } from '@angular/core';
import { Subject, interval, combineLatest } from 'rxjs';
import { takeUntil, switchMap, startWith } from 'rxjs/operators';
import { MetalPriceService } from '../../core/services/metal-price.service';
import { PortfolioService } from '../../core/services/portfolio.service';
import { AiInsightService } from '../../core/services/ai-insight.service';
import { UserService } from '../../core/services/user.service';

export interface MetalPrice {
  symbol: 'GOLD' | 'SILVER';
  price: number;
  change: number;
  changePercent: number;
  high24h: number;
  low24h: number;
  volume: number;
  lastUpdated: Date;
}

export interface PortfolioSummary {
  totalInvested: number;
  currentValue: number;
  totalPnL: number;
  pnlPercent: number;
  goldHolding: number;
  silverHolding: number;
  goldValue: number;
  silverValue: number;
}

@Component({
  selector: 'app-dashboard',
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss']
})
export class DashboardComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();

  goldPrice: MetalPrice | null = null;
  silverPrice: MetalPrice | null = null;
  portfolio: PortfolioSummary | null = null;
  aiInsight: string = '';
  isLoadingPrices = true;
  isLoadingPortfolio = true;
  userName = '';
  marketStatus = 'OPEN';
  priceChartData: any[] = [];
  recentTransactions: any[] = [];

  constructor(
    private metalPriceService: MetalPriceService,
    private portfolioService: PortfolioService,
    private aiInsightService: AiInsightService,
    private userService: UserService
  ) {}

  ngOnInit(): void {
    this.loadUserInfo();
    this.startLivePriceFeed();
    this.loadPortfolio();
    this.loadAiInsight();
    this.loadRecentTransactions();
  }

  private loadUserInfo(): void {
    this.userService.getCurrentUser()
      .pipe(takeUntil(this.destroy$))
      .subscribe(user => {
        this.userName = user.firstName;
      });
  }

  private startLivePriceFeed(): void {
    interval(5000)
      .pipe(
        startWith(0),
        switchMap(() => this.metalPriceService.getLivePrices()),
        takeUntil(this.destroy$)
      )
      .subscribe({
        next: (prices) => {
          this.goldPrice = prices.find(p => p.symbol === 'GOLD') || null;
          this.silverPrice = prices.find(p => p.symbol === 'SILVER') || null;
          this.isLoadingPrices = false;
        },
        error: (err) => {
          console.error('Price feed error:', err);
          this.isLoadingPrices = false;
        }
      });
  }

  private loadPortfolio(): void {
    this.portfolioService.getSummary()
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (portfolio) => {
          this.portfolio = portfolio;
          this.isLoadingPortfolio = false;
        },
        error: (err) => {
          console.error('Portfolio error:', err);
          this.isLoadingPortfolio = false;
        }
      });
  }

  private loadAiInsight(): void {
    this.aiInsightService.getDailyInsight()
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (insight) => {
          this.aiInsight = insight.message;
        }
      });
  }

  private loadRecentTransactions(): void {
    this.portfolioService.getRecentTransactions(5)
      .pipe(takeUntil(this.destroy$))
      .subscribe({
        next: (txns) => {
          this.recentTransactions = txns;
        }
      });
  }

  get greetingTime(): string {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good Morning';
    if (hour < 17) return 'Good Afternoon';
    return 'Good Evening';
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
