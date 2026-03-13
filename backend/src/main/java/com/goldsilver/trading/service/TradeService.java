package com.goldsilver.trading.service;

import com.goldsilver.trading.dto.TradeRequest;
import com.goldsilver.trading.dto.TradeResponse;
import com.goldsilver.trading.entity.Trade;
import com.goldsilver.trading.entity.User;
import com.goldsilver.trading.entity.Portfolio;
import com.goldsilver.trading.exception.*;
import com.goldsilver.trading.repository.TradeRepository;
import com.goldsilver.trading.repository.PortfolioRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.cache.annotation.CacheEvict;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class TradeService {

    private static final BigDecimal GST_RATE = BigDecimal.valueOf(0.03); // 3% GST
    private static final BigDecimal MIN_BUY_AMOUNT = BigDecimal.valueOf(10);
    private static final BigDecimal MAX_BUY_AMOUNT = BigDecimal.valueOf(200000);
    private static final BigDecimal MIN_SELL_GRAMS = BigDecimal.valueOf(0.0001);

    private final TradeRepository tradeRepository;
    private final PortfolioRepository portfolioRepository;
    private final WalletService walletService;
    private final PriceService priceService;
    private final VaultService vaultService;
    private final NotificationService notificationService;
    private final AuditService auditService;

    @Transactional
    @CacheEvict(value = {"portfolio", "holdings"}, allEntries = true)
    public TradeResponse executeTrade(TradeRequest request, User currentUser) {
        log.info("Executing {} trade for user {} on {}", 
                 request.getTradeType(), currentUser.getId(), request.getMetalType());

        // 1. Validate KYC
        validateKyc(currentUser);

        // 2. Get live price (with freshness check)
        BigDecimal currentPrice = priceService.getVerifiedPrice(request.getMetalType());

        // 3. Calculate trade amounts
        TradeCalculation calc = calculateTrade(request, currentPrice);

        // 4. Validate limits and balances
        validateTradeLimits(request, calc, currentUser);

        // 5. Create trade record (PENDING)
        Trade trade = Trade.builder()
            .user(currentUser)
            .metalType(Trade.MetalType.valueOf(request.getMetalType()))
            .tradeType(Trade.TradeType.valueOf(request.getTradeType()))
            .quantityGrams(calc.grams)
            .pricePerGram(currentPrice)
            .metalValue(calc.metalValue)
            .gstAmount(calc.gstAmount)
            .totalAmount(calc.totalAmount)
            .status(Trade.TradeStatus.PENDING)
            .ipAddress(request.getIpAddress())
            .deviceId(request.getDeviceId())
            .build();

        trade = tradeRepository.save(trade);

        try {
            // 6. Execute financial transaction
            if (request.getTradeType().equals("BUY")) {
                executeBuyTrade(trade, currentUser, calc);
            } else {
                executeSellTrade(trade, currentUser, calc);
            }

            // 7. Update trade status to SUCCESS
            trade.setStatus(Trade.TradeStatus.SUCCESS);
            trade.setCompletedAt(LocalDateTime.now());
            trade = tradeRepository.save(trade);

            // 8. Send notifications (async)
            notificationService.sendTradeNotification(trade);

            // 9. Audit log
            auditService.logTrade(trade);

            log.info("Trade {} completed successfully", trade.getId());
            return TradeResponse.fromEntity(trade);

        } catch (Exception e) {
            log.error("Trade {} failed: {}", trade.getId(), e.getMessage());
            trade.setStatus(Trade.TradeStatus.FAILED);
            trade.setFailureReason(e.getMessage());
            tradeRepository.save(trade);
            throw new TradeExecutionException("Trade failed: " + e.getMessage(), trade.getId());
        }
    }

    private void executeBuyTrade(Trade trade, User user, TradeCalculation calc) {
        // Debit wallet
        walletService.debit(user.getId(), calc.totalAmount, 
                           "GOLD/SILVER PURCHASE - " + trade.getId());

        // Allocate metal in vault
        String receiptId = vaultService.allocateMetal(
            trade.getMetalType().name(),
            calc.grams,
            user.getId().toString()
        );
        trade.setVaultReceiptId(receiptId);

        // Update portfolio
        Portfolio portfolio = portfolioRepository
            .findByUserIdAndMetalType(user.getId(), trade.getMetalType())
            .orElse(Portfolio.builder().user(user).metalType(trade.getMetalType()).build());

        portfolio.setTotalGrams(portfolio.getTotalGrams().add(calc.grams));
        portfolio.setTotalInvested(portfolio.getTotalInvested().add(calc.metalValue));
        portfolio.setAvgBuyPrice(
            portfolio.getTotalInvested().divide(portfolio.getTotalGrams(), 4, RoundingMode.HALF_UP)
        );
        portfolioRepository.save(portfolio);
    }

    private void executeSellTrade(Trade trade, User user, TradeCalculation calc) {
        // Release metal from vault
        vaultService.releaseMetal(
            trade.getMetalType().name(),
            calc.grams,
            user.getId().toString()
        );

        // Credit wallet (after GST deduction - GST paid by buyer, seller gets net amount)
        BigDecimal creditAmount = calc.metalValue; // Seller receives metal value without GST
        walletService.credit(user.getId(), creditAmount, 
                            "GOLD/SILVER SALE - " + trade.getId());

        // Update portfolio
        Portfolio portfolio = portfolioRepository
            .findByUserIdAndMetalType(user.getId(), trade.getMetalType())
            .orElseThrow(() -> new InsufficientHoldingsException("No holdings found"));

        BigDecimal newGrams = portfolio.getTotalGrams().subtract(calc.grams);
        if (newGrams.compareTo(BigDecimal.ZERO) < 0) {
            throw new InsufficientHoldingsException("Insufficient holdings");
        }

        BigDecimal costBasis = portfolio.getAvgBuyPrice().multiply(calc.grams);
        portfolio.setTotalGrams(newGrams);
        portfolio.setTotalInvested(portfolio.getTotalInvested().subtract(costBasis));

        if (newGrams.compareTo(BigDecimal.ZERO) > 0) {
            portfolio.setAvgBuyPrice(
                portfolio.getTotalInvested().divide(newGrams, 4, RoundingMode.HALF_UP)
            );
        }
        portfolioRepository.save(portfolio);
    }

    private TradeCalculation calculateTrade(TradeRequest request, BigDecimal pricePerGram) {
        BigDecimal grams;
        BigDecimal metalValue;

        if ("AMOUNT".equals(request.getInputMode())) {
            metalValue = BigDecimal.valueOf(request.getInputValue());
            grams = metalValue.divide(pricePerGram, 6, RoundingMode.DOWN);
        } else {
            grams = BigDecimal.valueOf(request.getInputValue());
            metalValue = grams.multiply(pricePerGram).setScale(2, RoundingMode.HALF_UP);
        }

        BigDecimal gstAmount = metalValue.multiply(GST_RATE).setScale(2, RoundingMode.HALF_UP);
        BigDecimal totalAmount = metalValue.add(gstAmount);

        return new TradeCalculation(grams, metalValue, gstAmount, totalAmount);
    }

    private void validateKyc(User user) {
        if (user.getKycStatus() != User.KycStatus.VERIFIED) {
            throw new KycNotCompletedException("KYC verification required to trade");
        }
    }

    private void validateTradeLimits(TradeRequest request, TradeCalculation calc, User user) {
        if ("BUY".equals(request.getTradeType())) {
            if (calc.metalValue.compareTo(MIN_BUY_AMOUNT) < 0) {
                throw new TradeLimitException("Minimum buy amount is ₹" + MIN_BUY_AMOUNT);
            }
            if (calc.totalAmount.compareTo(MAX_BUY_AMOUNT) > 0) {
                throw new TradeLimitException("Maximum buy amount is ₹" + MAX_BUY_AMOUNT);
            }
            BigDecimal walletBalance = walletService.getBalance(user.getId());
            if (calc.totalAmount.compareTo(walletBalance) > 0) {
                throw new InsufficientFundsException("Insufficient wallet balance");
            }
        } else {
            if (calc.grams.compareTo(MIN_SELL_GRAMS) < 0) {
                throw new TradeLimitException("Minimum sell quantity is " + MIN_SELL_GRAMS + "g");
            }
        }
    }

    record TradeCalculation(
        BigDecimal grams,
        BigDecimal metalValue,
        BigDecimal gstAmount,
        BigDecimal totalAmount
    ) {}
}
