package com.goldsilver.trading.entity;

import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "trades", indexes = {
    @Index(name = "idx_trade_user_id", columnList = "user_id"),
    @Index(name = "idx_trade_metal_type", columnList = "metal_type"),
    @Index(name = "idx_trade_created_at", columnList = "created_at"),
    @Index(name = "idx_trade_status", columnList = "status")
})
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class Trade {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", updatable = false, nullable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @Enumerated(EnumType.STRING)
    @Column(name = "metal_type", nullable = false, length = 10)
    private MetalType metalType;

    @Enumerated(EnumType.STRING)
    @Column(name = "trade_type", nullable = false, length = 10)
    private TradeType tradeType;

    @Column(name = "quantity_grams", nullable = false, precision = 15, scale = 6)
    private BigDecimal quantityGrams;

    @Column(name = "price_per_gram", nullable = false, precision = 15, scale = 4)
    private BigDecimal pricePerGram;

    @Column(name = "metal_value", nullable = false, precision = 15, scale = 2)
    private BigDecimal metalValue;

    @Column(name = "gst_amount", nullable = false, precision = 15, scale = 2)
    private BigDecimal gstAmount;

    @Column(name = "total_amount", nullable = false, precision = 15, scale = 2)
    private BigDecimal totalAmount;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    @Builder.Default
    private TradeStatus status = TradeStatus.PENDING;

    @Column(name = "vault_receipt_id", length = 100)
    private String vaultReceiptId;

    @Column(name = "payment_reference", length = 100)
    private String paymentReference;

    @Column(name = "failure_reason", length = 500)
    private String failureReason;

    @Column(name = "ip_address", length = 50)
    private String ipAddress;

    @Column(name = "device_id", length = 100)
    private String deviceId;

    @CreationTimestamp
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @UpdateTimestamp
    @Column(name = "updated_at")
    private LocalDateTime updatedAt;

    @Column(name = "completed_at")
    private LocalDateTime completedAt;

    public enum MetalType {
        GOLD, SILVER
    }

    public enum TradeType {
        BUY, SELL
    }

    public enum TradeStatus {
        PENDING, PROCESSING, SUCCESS, FAILED, CANCELLED, REFUNDED
    }
}
