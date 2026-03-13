"""
AI API Router - endpoints for LLM-powered features
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List, Optional
from pydantic import BaseModel

from app.services.ai_service import AIService
from app.models.ai_models import (
    AIInsight, MarketAnalysis, ChatMessage,
    PricePrediction, SentimentResult
)
from app.core.auth import get_current_user
from app.core.rate_limiter import RateLimiter

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])
ai_service = AIService()
rate_limiter = RateLimiter()


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    userMessage: str
    context: Optional[str] = "gold_silver_trading"


class RecommendationRequest(BaseModel):
    portfolio: dict


@router.get("/daily-insight", response_model=AIInsight)
async def get_daily_insight(current_user=Depends(get_current_user)):
    """Get AI-generated daily market insight"""
    try:
        return await ai_service.get_daily_insight()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market-analysis", response_model=MarketAnalysis)
async def get_market_analysis(current_user=Depends(get_current_user)):
    """Comprehensive AI-powered market analysis"""
    try:
        return await ai_service.get_market_analysis()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat", response_model=ChatMessage)
async def chat(
    request: ChatRequest,
    current_user=Depends(get_current_user)
):
    """AI chat assistant for trading queries"""
    # Rate limit: 20 messages per hour per user
    await rate_limiter.check(f"chat:{current_user.id}", limit=20, window=3600)

    try:
        return await ai_service.chat(request.messages, request.userMessage)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predict/{metal_type}")
async def predict_price(
    metal_type: str,
    horizon: str = "1W",
    current_user=Depends(get_current_user)
):
    """AI price prediction for gold or silver"""
    if metal_type.upper() not in ["GOLD", "SILVER"]:
        raise HTTPException(status_code=400, detail="Invalid metal type")
    if horizon not in ["1D", "1W", "1M"]:
        raise HTTPException(status_code=400, detail="Invalid horizon. Use 1D, 1W, or 1M")

    try:
        return await ai_service.predict_price(metal_type.upper(), horizon)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sentiment", response_model=SentimentResult)
async def get_sentiment(current_user=Depends(get_current_user)):
    """Real-time market sentiment analysis"""
    try:
        return await ai_service.analyze_sentiment()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommend")
async def get_recommendation(
    request: RecommendationRequest,
    current_user=Depends(get_current_user)
):
    """Personalized portfolio recommendation"""
    try:
        return await ai_service.get_personalized_recommendation(request.portfolio)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
