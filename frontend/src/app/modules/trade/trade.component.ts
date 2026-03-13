import { Component, OnInit, OnDestroy } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Subject } from 'rxjs';
import { takeUntil, debounceTime, distinctUntilChanged } from 'rxjs/operators';
import { MetalPriceService } from '../../core/services/metal-price.service';
import { TradeService } from '../../core/services/trade.service';
import { WalletService } from '../../core/services/wallet.service';
import { ToastService } from '../../shared/services/toast.service';

export type MetalType = 'GOLD' | 'SILVER';
export type TradeMode = 'BUY' | 'SELL';
export type InputMode = 'AMOUNT' | 'GRAMS';

@Component({
  selector: 'app-trade',
  templateUrl: './trade.component.html',
  styleUrls: ['./trade.component.scss']
})
export class TradeComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();

  metalType: MetalType = 'GOLD';
  tradeMode: TradeMode = 'BUY';
  inputMode: InputMode = 'AMOUNT';

  tradeForm: FormGroup;
  currentPrice = 0;
  walletBalance = 0;
  availableGrams = 0;
  estimatedGrams = 0;
  estimatedAmount = 0;
  gst = 0;
  totalPayable = 0;
  minBuyAmount = 10;
  maxBuyAmount = 200000;

  isProcessing = false;
  showConfirmModal = false;
  priceRefreshCountdown = 30;
  priceTimer: any;

  constructor(
    private fb: FormBuilder,
    private route: ActivatedRoute,
    private router: Router,
    private metalPriceService: MetalPriceService,
    private tradeService: TradeService,
    private walletService: WalletService,
    private toastService: ToastService
  ) {
    this.tradeForm = this.fb.group({
      inputValue: ['', [Validators.required, Validators.min(0.01)]]
    });
  }

  ngOnInit(): void {
    this.route.params.pipe(takeUntil(this.destroy$)).subscribe(params => {
      this.metalType = (params['metal'] || 'gold').toUpperCase() as MetalType;
      this.loadPrice();
      this.loadHoldings();
    });

    this.tradeForm.get('inputValue')!.valueChanges
      .pipe(debounceTime(300), distinctUntilChanged(), takeUntil(this.destroy$))
      .subscribe(value => this.calculateTrade(value));

    this.loadWalletBalance();
    this.startPriceRefreshTimer();
  }

  private loadPrice(): void {
    this.metalPriceService.getPrice(this.metalType)
      .pipe(takeUntil(this.destroy$))
      .subscribe(price => {
        this.currentPrice = price.price;
        this.calculateTrade(this.tradeForm.get('inputValue')!.value);
      });
  }

  private loadWalletBalance(): void {
    this.walletService.getBalance()
      .pipe(takeUntil(this.destroy$))
      .subscribe(bal => this.walletBalance = bal.available);
  }

  private loadHoldings(): void {
    this.tradeService.getHoldings(this.metalType)
      .pipe(takeUntil(this.destroy$))
      .subscribe(holding => this.availableGrams = holding.grams);
  }

  private startPriceRefreshTimer(): void {
    this.priceTimer = setInterval(() => {
      this.priceRefreshCountdown--;
      if (this.priceRefreshCountdown <= 0) {
        this.priceRefreshCountdown = 30;
        this.loadPrice();
      }
    }, 1000);
  }

  calculateTrade(value: number | string): void {
    const numVal = parseFloat(String(value)) || 0;
    if (numVal <= 0) {
      this.estimatedGrams = 0;
      this.estimatedAmount = 0;
      this.gst = 0;
      this.totalPayable = 0;
      return;
    }

    if (this.inputMode === 'AMOUNT') {
      this.estimatedAmount = numVal;
      this.gst = numVal * 0.03; // 3% GST on gold/silver
      this.totalPayable = numVal + this.gst;
      this.estimatedGrams = numVal / this.currentPrice;
    } else {
      this.estimatedGrams = numVal;
      this.estimatedAmount = numVal * this.currentPrice;
      this.gst = this.estimatedAmount * 0.03;
      this.totalPayable = this.estimatedAmount + this.gst;
    }
  }

  toggleInputMode(): void {
    this.inputMode = this.inputMode === 'AMOUNT' ? 'GRAMS' : 'AMOUNT';
    this.tradeForm.patchValue({ inputValue: '' });
    this.estimatedGrams = 0;
    this.estimatedAmount = 0;
  }

  setPresetAmount(amount: number): void {
    this.inputMode = 'AMOUNT';
    this.tradeForm.patchValue({ inputValue: amount });
  }

  openConfirmModal(): void {
    if (this.tradeForm.invalid || this.totalPayable <= 0) return;
    if (this.tradeMode === 'BUY' && this.totalPayable > this.walletBalance) {
      this.toastService.showError('Insufficient wallet balance');
      return;
    }
    if (this.tradeMode === 'SELL' && this.estimatedGrams > this.availableGrams) {
      this.toastService.showError(`Insufficient ${this.metalType.toLowerCase()} holdings`);
      return;
    }
    this.showConfirmModal = true;
  }

  async confirmTrade(): Promise<void> {
    this.isProcessing = true;
    this.showConfirmModal = false;

    try {
      const tradeRequest = {
        metalType: this.metalType,
        tradeType: this.tradeMode,
        inputMode: this.inputMode,
        inputValue: parseFloat(this.tradeForm.get('inputValue')!.value),
        pricePerGram: this.currentPrice,
        estimatedGrams: this.estimatedGrams,
        totalAmount: this.totalPayable
      };

      const result = await this.tradeService.executeTrade(tradeRequest).toPromise();
      this.toastService.showSuccess(
        `${this.tradeMode === 'BUY' ? 'Purchased' : 'Sold'} ${this.estimatedGrams.toFixed(4)}g of ${this.metalType} successfully!`
      );
      this.router.navigate(['/portfolio']);
    } catch (error: any) {
      this.toastService.showError(error?.message || 'Trade failed. Please try again.');
    } finally {
      this.isProcessing = false;
    }
  }

  get metalColor(): string {
    return this.metalType === 'GOLD' ? '#d97706' : '#64748b';
  }

  get metalGradient(): string {
    return this.metalType === 'GOLD'
      ? 'linear-gradient(135deg, #f59e0b, #d97706)'
      : 'linear-gradient(135deg, #94a3b8, #475569)';
  }

  ngOnDestroy(): void {
    clearInterval(this.priceTimer);
    this.destroy$.next();
    this.destroy$.complete();
  }
}
