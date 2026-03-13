package com.goldsilver.trading.controller;

import com.goldsilver.trading.dto.*;
import com.goldsilver.trading.entity.User;
import com.goldsilver.trading.service.TradeService;
import com.goldsilver.trading.service.PortfolioService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/trades")
@RequiredArgsConstructor
@Tag(name = "Trades", description = "Digital gold & silver trading endpoints")
@SecurityRequirement(name = "bearerAuth")
public class TradeController {

    private final TradeService tradeService;
    private final PortfolioService portfolioService;

    @PostMapping("/execute")
    @Operation(summary = "Execute a buy or sell trade")
    public ResponseEntity<TradeResponse> executeTrade(
            @Valid @RequestBody TradeRequest request,
            @AuthenticationPrincipal User currentUser
    ) {
        TradeResponse response = tradeService.executeTrade(request, currentUser);
        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    @GetMapping("/history")
    @Operation(summary = "Get trade history with pagination")
    public ResponseEntity<Page<TradeResponse>> getTradeHistory(
            @RequestParam(required = false) String metalType,
            @RequestParam(required = false) String tradeType,
            @PageableDefault(size = 20, sort = "createdAt") Pageable pageable,
            @AuthenticationPrincipal User currentUser
    ) {
        Page<TradeResponse> history = tradeService.getTradeHistory(
            currentUser.getId(), metalType, tradeType, pageable
        );
        return ResponseEntity.ok(history);
    }

    @GetMapping("/{tradeId}")
    @Operation(summary = "Get trade details by ID")
    public ResponseEntity<TradeResponse> getTradeById(
            @PathVariable UUID tradeId,
            @AuthenticationPrincipal User currentUser
    ) {
        TradeResponse trade = tradeService.getTradeById(tradeId, currentUser.getId());
        return ResponseEntity.ok(trade);
    }

    @GetMapping("/holdings")
    @Operation(summary = "Get all metal holdings")
    public ResponseEntity<List<HoldingResponse>> getAllHoldings(
            @AuthenticationPrincipal User currentUser
    ) {
        List<HoldingResponse> holdings = portfolioService.getAllHoldings(currentUser.getId());
        return ResponseEntity.ok(holdings);
    }

    @GetMapping("/holdings/{metalType}")
    @Operation(summary = "Get holding for specific metal")
    public ResponseEntity<HoldingResponse> getHolding(
            @PathVariable String metalType,
            @AuthenticationPrincipal User currentUser
    ) {
        HoldingResponse holding = portfolioService.getHolding(
            currentUser.getId(), metalType.toUpperCase()
        );
        return ResponseEntity.ok(holding);
    }

    @GetMapping("/summary")
    @Operation(summary = "Get portfolio summary")
    public ResponseEntity<PortfolioSummaryResponse> getPortfolioSummary(
            @AuthenticationPrincipal User currentUser
    ) {
        PortfolioSummaryResponse summary = portfolioService.getSummary(currentUser.getId());
        return ResponseEntity.ok(summary);
    }
}
