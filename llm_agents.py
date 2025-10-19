"""
LLM Consensus Engine
====================

This module handles communication with LLM APIs (DeepSeek and OpenAI)
to get strategic analysis and approval for trading signals.
"""

import requests
import json
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


class LLMConsensusEngine:
    """
    Manages LLM-based trade approval using multiple AI agents
    """
    
    def __init__(self, deepseek_api_key: str, openai_api_key: str):
        self.deepseek_api_key = deepseek_api_key
        self.openai_api_key = openai_api_key
        
        self.deepseek_url = "https://api.deepseek.com/v1/chat/completions"
        self.openai_url = "https://api.openai.com/v1/chat/completions"
    
    def query_deepseek(self, prompt: str) -> Dict:
        """Query DeepSeek API"""
        try:
            response = requests.post(
                self.deepseek_url,
                headers={
                    "Authorization": f"Bearer {self.deepseek_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 300,
                    "temperature": 0.3,
                },
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"DeepSeek API error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"DeepSeek API exception: {e}")
            return None
    
    def query_openai(self, prompt: str) -> Dict:
        """Query OpenAI API"""
        try:
            response = requests.post(
                self.openai_url,
                headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 300,
                    "temperature": 0.3,
                },
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"OpenAI API error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"OpenAI API exception: {e}")
            return None
    
    def parse_llm_response(self, response_text: str) -> Tuple[str, int, str]:
        """
        Parse LLM response to extract decision, confidence, and reasoning
        
        Returns:
            Tuple of (decision, confidence, reasoning)
        """
        text = response_text.upper()
        
        # Extract decision
        if 'APPROVE' in text:
            decision = 'APPROVE'
        elif 'REJECT' in text:
            decision = 'REJECT'
        else:
            decision = 'REJECT'  # Default to reject if unclear
        
        # Extract confidence (look for percentage)
        confidence = 50  # Default
        import re
        conf_match = re.search(r'(\d+)%', response_text)
        if conf_match:
            confidence = int(conf_match.group(1))
        
        # Reasoning is the full response
        reasoning = response_text.strip()
        
        return decision, confidence, reasoning
    
    def create_analysis_prompt(self, signal_data: Dict) -> str:
        """Create prompt for LLM analysis"""
        prompt = f"""You are an expert forex trading analyst. Analyze this trading signal and decide whether to APPROVE or REJECT it.

SIGNAL DETAILS:
Symbol: {signal_data['symbol']}
Action: {signal_data['action']}
Strategy: {signal_data.get('strategy', 'Unknown')}
Technical Confidence: {signal_data['confidence']:.1f}%

TECHNICAL INDICATORS:
{json.dumps({k: v for k, v in signal_data.items() if k not in ['symbol', 'action', 'confidence', 'balance', 'lot_size']}, indent=2)}

RISK PARAMETERS:
Account Balance: ${signal_data['balance']:,.2f}
Position Size: {signal_data['lot_size']} lots
Stop Loss: {signal_data['stop_loss']} pips
Take Profit: {signal_data['take_profit']} pips
Risk/Reward: {signal_data['risk_reward']}:1

Provide your analysis in this format:
Decision: APPROVE or REJECT
Confidence: X% (0-100)
Reasoning: Brief explanation (2-3 sentences)

Focus on:
1. Is the technical setup valid?
2. Is the risk/reward favorable?
3. Are market conditions suitable?
4. Is position sizing appropriate?"""
        
        return prompt
    
    def get_consensus(self, signal_data: Dict, min_confidence: int = 55) -> Tuple[bool, Dict]:
        """
        Get consensus from both LLM agents
        
        Returns:
            Tuple of (approved, consensus_data)
        """
        prompt = self.create_analysis_prompt(signal_data)
        
        # Query DeepSeek
        deepseek_response = self.query_deepseek(prompt)
        if deepseek_response:
            deepseek_text = deepseek_response['choices'][0]['message']['content']
            deepseek_decision, deepseek_conf, deepseek_reasoning = self.parse_llm_response(deepseek_text)
        else:
            deepseek_decision, deepseek_conf, deepseek_reasoning = 'REJECT', 0, 'API Error'
        
        # Query OpenAI
        openai_response = self.query_openai(prompt)
        if openai_response:
            openai_text = openai_response['choices'][0]['message']['content']
            openai_decision, openai_conf, openai_reasoning = self.parse_llm_response(openai_text)
        else:
            openai_decision, openai_conf, openai_reasoning = 'REJECT', 0, 'API Error'
        
        # Calculate consensus
        avg_confidence = (deepseek_conf + openai_conf) / 2
        
        # Decision logic
        both_approve = (deepseek_decision == 'APPROVE' and openai_decision == 'APPROVE')
        one_strong_approve = (
            (deepseek_decision == 'APPROVE' and deepseek_conf >= 75) or
            (openai_decision == 'APPROVE' and openai_conf >= 75)
        )
        
        approved = (both_approve or one_strong_approve) and avg_confidence >= min_confidence
        
        # Log consensus
        logger.info("\n" + "=" * 70)
        logger.info(f"LLM CONSENSUS ANALYSIS: {signal_data['symbol']} {signal_data['action']}")
        logger.info("=" * 70)
        logger.info(f"[DeepSeek Analyst] Decision: {deepseek_decision} | Confidence: {deepseek_conf}%")
        logger.info(f"[OpenAI Strategist] Decision: {openai_decision} | Confidence: {openai_conf}%")
        logger.info("")
        
        if approved:
            logger.info(f"[APPROVED] Consensus: {avg_confidence:.1f}%")
        else:
            logger.info(f"[REJECTED] Consensus: {avg_confidence:.1f}%")
        
        logger.info("=" * 70)
        
        consensus_data = {
            'approved': approved,
            'avg_confidence': avg_confidence,
            'deepseek': {
                'decision': deepseek_decision,
                'confidence': deepseek_conf,
                'reasoning': deepseek_reasoning,
            },
            'openai': {
                'decision': openai_decision,
                'confidence': openai_conf,
                'reasoning': openai_reasoning,
            },
            'reasoning': f"DeepSeek: {deepseek_reasoning[:100]}... | OpenAI: {openai_reasoning[:100]}..."
        }
        
        return approved, consensus_data

