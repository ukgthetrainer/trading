"""
AI Service - LLM-powered market analysis and chat
Uses LangChain + OpenAI/Anthropic for intelligent insights
"""

import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferWindowMemory
from langchain_community.tools import DuckDuckGoSearchRun
from langchain.agents import AgentExecutor, create_react_agent
from langchain import hub

from app.core.config import settings
from app.core.vector_store import VectorStoreService
from app.models.ai_models import (
    AIInsight, MarketAnalysis, ChatMessage, PricePrediction, SentimentResult
)
from app.services.price_service import PriceService


class AIService:
    """AI Service for market analysis and chat"""

    def __init__(self):
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            anthropic_api_key=settings.ANTHROPIC_API_KEY,
            temperature=0.3,
            max_tokens=1024
        )
        self.vector_store = VectorStoreService()
        self.price_service = PriceService()
        self.search_tool = DuckDuckGoSearchRun()

        # System prompt for trading assistant
        self.trading_system_prompt = """You are an expert financial advisor specializing in 
        digital gold and silver trading in India. You have deep knowledge of:
        - MCX commodity markets
        - Global gold/silver price factors (USD, Fed rates, inflation, geopolitical events)
        - Indian market dynamics (rupee rate, import duty, demand seasonality)
        - Technical analysis for precious metals
        - GST and tax implications for digital gold/silver in India
        
        Always provide:
        1. Clear, actionable insights
        2. Risk warnings when appropriate  
        3. Data-backed recommendations
        4. Context about market conditions
        
        Keep responses concise for mobile app users. Use INR (₹) for prices.
        Never guarantee returns. Always mention this is not SEBI-registered advice."""

    async def get_daily_insight(self) -> AIInsight:
        """Generate daily market insight using LLM"""
        gold_price = await self.price_service.get_current_price("GOLD")
        silver_price = await self.price_service.get_current_price("SILVER")

        # Fetch relevant news from vector store
        recent_news = await self.vector_store.similarity_search(
            "gold silver commodity market India",
            k=5,
            filter={"date": {"$gte": (datetime.now() - timedelta(days=1)).isoformat()}}
        )

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.trading_system_prompt),
            HumanMessagePromptTemplate.from_template(
                """Generate a brief market insight for today based on:
                - Gold price: ₹{gold_price}/g
                - Silver price: ₹{silver_price}/g  
                - Recent news: {news}
                
                Provide a 2-3 sentence insight that's actionable for retail investors.
                Include market sentiment (BULLISH/BEARISH/NEUTRAL) and confidence (0-100)."""
            )
        ])

        chain = LLMChain(llm=self.llm, prompt=prompt)
        
        result = await chain.arun(
            gold_price=gold_price.price,
            silver_price=silver_price.price,
            news="\n".join([doc.page_content for doc in recent_news[:3]])
        )

        # Parse structured response
        return AIInsight(
            message=result.strip(),
            sentiment=self._extract_sentiment(result),
            confidence=self._extract_confidence(result),
            metalType="BOTH",
            generatedAt=datetime.now(),
            sources=["MCX", "LBMA", "Reuters"]
        )

    async def get_market_analysis(self) -> MarketAnalysis:
        """Comprehensive market analysis using agent with web search"""
        tools = [self.search_tool]
        
        agent_prompt = hub.pull("hwchase17/react")
        agent = create_react_agent(self.llm, tools, agent_prompt)
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=3)

        gold_price = await self.price_service.get_current_price("GOLD")
        silver_price = await self.price_service.get_current_price("SILVER")

        query = f"""Analyze the current gold and silver market as of today.
        Current prices: Gold ₹{gold_price.price}/g, Silver ₹{silver_price.price}/g
        
        Provide analysis including:
        1. Gold market outlook (1-2 sentences)
        2. Silver market outlook (1-2 sentences)
        3. Top 3 global factors affecting prices
        4. Technical analysis summary
        5. Overall recommendation (BUY/HOLD/SELL)
        6. Risk level (LOW/MEDIUM/HIGH)
        
        Return as JSON format."""

        result = await agent_executor.ainvoke({"input": query})
        
        return self._parse_market_analysis(result["output"])

    async def chat(self, messages: List[ChatMessage], user_message: str) -> ChatMessage:
        """AI chat assistant for trading queries"""
        # Retrieve relevant context from vector store
        context_docs = await self.vector_store.similarity_search(user_message, k=3)
        context = "\n".join([doc.page_content for doc in context_docs])

        # Build conversation history
        conversation_history = []
        for msg in messages[-10:]:  # Last 10 messages
            if msg.role == "user":
                conversation_history.append({"role": "user", "content": msg.content})
            else:
                conversation_history.append({"role": "assistant", "content": msg.content})

        full_prompt = f"""Context from market data:
{context}

User question: {user_message}"""

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.trading_system_prompt),
            *[(m["role"], m["content"]) for m in conversation_history],
            HumanMessagePromptTemplate.from_template("{input}")
        ])

        chain = LLMChain(llm=self.llm, prompt=prompt)
        response = await chain.arun(input=full_prompt)

        return ChatMessage(
            id=f"msg_{datetime.now().timestamp()}",
            role="assistant",
            content=response.strip(),
            timestamp=datetime.now()
        )

    async def predict_price(self, metal_type: str, horizon: str) -> PricePrediction:
        """Price prediction using LLM analysis + historical patterns"""
        historical_data = await self.price_service.get_historical_prices(metal_type, "30D")
        current_price = await self.price_service.get_current_price(metal_type)

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.trading_system_prompt),
            HumanMessagePromptTemplate.from_template(
                """Based on {metal_type} historical prices over last 30 days and current price ₹{current_price}/g,
                predict the price for {horizon} horizon.
                
                Provide:
                - Predicted price range (min, max, most likely)
                - Key factors driving the prediction
                - Confidence level (0-100)
                - Risk factors
                
                Format as JSON."""
            )
        ])

        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = await chain.arun(
            metal_type=metal_type,
            current_price=current_price.price,
            horizon=horizon
        )

        return self._parse_prediction(result, current_price.price)

    async def analyze_sentiment(self) -> SentimentResult:
        """Real-time sentiment analysis from news"""
        recent_news = await self.vector_store.similarity_search(
            "gold silver commodity news",
            k=10
        )

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.trading_system_prompt),
            HumanMessagePromptTemplate.from_template(
                """Analyze market sentiment from these news snippets:
                {news}
                
                Return JSON with:
                - goldSentiment: BULLISH/BEARISH/NEUTRAL
                - silverSentiment: BULLISH/BEARISH/NEUTRAL
                - goldScore: -1 to 1
                - silverScore: -1 to 1
                - keyThemes: list of 3 key themes
                - fearGreedIndex: 0-100"""
            )
        ])

        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = await chain.arun(
            news="\n".join([doc.page_content for doc in recent_news])
        )

        return self._parse_sentiment(result)

    async def get_personalized_recommendation(self, portfolio: Dict[str, Any]) -> Dict:
        """Personalized investment recommendation based on portfolio"""
        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.trading_system_prompt),
            HumanMessagePromptTemplate.from_template(
                """User portfolio: {portfolio}
                
                Provide personalized recommendation:
                1. Portfolio allocation suggestion (gold % vs silver %)
                2. Whether to buy more, hold, or partially sell
                3. Risk assessment of current portfolio
                4. Target prices to consider buying/selling
                5. Next action to take
                
                Be specific and actionable. Format as JSON."""
            )
        ])

        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = await chain.arun(portfolio=json.dumps(portfolio))

        try:
            return json.loads(result)
        except:
            return {"recommendation": result, "error": "Could not parse structured response"}

    def _extract_sentiment(self, text: str) -> str:
        text_upper = text.upper()
        if "BULLISH" in text_upper:
            return "BULLISH"
        elif "BEARISH" in text_upper:
            return "BEARISH"
        return "NEUTRAL"

    def _extract_confidence(self, text: str) -> int:
        import re
        matches = re.findall(r'\b(\d{1,3})%\b', text)
        for m in matches:
            val = int(m)
            if 0 <= val <= 100:
                return val
        return 65  # default

    def _parse_market_analysis(self, text: str) -> MarketAnalysis:
        try:
            data = json.loads(text)
            return MarketAnalysis(**data)
        except:
            return MarketAnalysis(
                goldOutlook="Market analysis unavailable",
                silverOutlook="Market analysis unavailable",
                globalFactors=["Data unavailable"],
                technicalAnalysis="Technical analysis unavailable",
                recommendation="HOLD",
                riskLevel="MEDIUM"
            )

    def _parse_prediction(self, text: str, current_price: float) -> PricePrediction:
        try:
            data = json.loads(text)
            return PricePrediction(**data)
        except:
            return PricePrediction(
                predictedMin=current_price * 0.97,
                predictedMax=current_price * 1.03,
                predictedMostLikely=current_price * 1.01,
                confidence=50,
                keyFactors=["Analysis unavailable"],
                riskFactors=["Analysis unavailable"]
            )

    def _parse_sentiment(self, text: str) -> SentimentResult:
        try:
            data = json.loads(text)
            return SentimentResult(**data)
        except:
            return SentimentResult(
                goldSentiment="NEUTRAL",
                silverSentiment="NEUTRAL",
                goldScore=0.0,
                silverScore=0.0,
                keyThemes=["Market data being processed"],
                fearGreedIndex=50
            )
