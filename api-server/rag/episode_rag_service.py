# Episode RAG 서비스 - Episode 데이터 검색 및 RAG 프롬프트 생성
"""
EpisodeRAGService: Episode 데이터를 활용한 RAG 검색 서비스

주요 기능:
- Episode 임베딩 생성 및 저장
- 유사한 Episode 검색
- RAG 프롬프트 생성
"""

from typing import List, Dict, Optional
import logging

class EpisodeRAGService:
    """Episode 기반 RAG 서비스"""
    
    def __init__(self, db_session=None):
        """
        Episode RAG 서비스 초기화
        
        Args:
            db_session: 데이터베이스 세션 (선택사항)
        """
        self.db = db_session
        self.logger = logging.getLogger(__name__)
        self._embedding_service = None  # 지연 로딩
    
    def _get_embedding_service(self):
        """임베딩 서비스 지연 로딩"""
        if self._embedding_service is None:
            from .embedding_service import EmbeddingService
            self._embedding_service = EmbeddingService()
        return self._embedding_service
    
    def create_episode_embedding(self, episode_data: Dict) -> Optional[Dict]:
        """
        Episode 데이터로부터 임베딩 생성
        
        Args:
            episode_data: Episode 데이터 딕셔너리
            
        Returns:
            Dict: 생성된 임베딩 정보 또는 None
        """
        try:
            # Episode에서 텍스트 추출
            content_text = self._build_content_text(episode_data)
            if not content_text.strip():
                self.logger.warning("Episode에서 유효한 텍스트를 추출할 수 없습니다")
                return None
            
            # 임베딩 생성
            embedding_service = self._get_embedding_service()
            embedding = embedding_service.encode_text(content_text)
            
            return {
                "content_text": content_text,
                "embedding": embedding,
                "episode_id": episode_data.get("id"),
                "model_name": embedding_service.model_name
            }
            
        except Exception as e:
            self.logger.error(f"Episode 임베딩 생성 실패: {e}")
            return None
    
    def search_similar_episodes(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        쿼리와 유사한 Episode 검색
        
        Args:
            query: 검색 쿼리
            top_k: 반환할 최대 결과 수
            
        Returns:
            List[Dict]: 유사한 Episode 리스트
        """
        try:
            # 현재는 더미 데이터 반환 (실제 DB 연동 전)
            self.logger.info(f"Episode 검색 요청: {query} (top_k={top_k})")
            
            # TODO: 실제 벡터 검색 구현
            dummy_episodes = [
                {
                    "id": 1,
                    "user_prompt": "골에 도달해줘",
                    "plan": "오른쪽으로 3번 이동",
                    "score": 95,
                    "similarity_score": 0.85
                },
                {
                    "id": 2,
                    "user_prompt": "빠르게 이동해",
                    "plan": "최단 경로로 이동",
                    "score": 88,
                    "similarity_score": 0.72
                }
            ]
            
            return dummy_episodes[:top_k]
            
        except Exception as e:
            self.logger.error(f"Episode 검색 실패: {e}")
            return []
    
    def create_rag_prompt(self, query: str, similar_episodes: List[Dict]) -> str:
        """
        Episode 기반 RAG 프롬프트 생성
        
        Args:
            query: 사용자 쿼리
            similar_episodes: 유사한 Episode 리스트
            
        Returns:
            str: 생성된 RAG 프롬프트
        """
        if not similar_episodes:
            return f"사용자 요청: {query}\n\n계획을 세워주세요."
        
        try:
            # 유사한 Episode들을 컨텍스트로 구성
            context_parts = []
            for i, episode in enumerate(similar_episodes, 1):
                similarity = episode.get('similarity_score', 0) * 100
                score = episode.get('score', 0)
                
                context_part = f"""에피소드 {i} (유사도: {similarity:.1f}%, 점수: {score}/100):
- 요청: {episode.get('user_prompt', 'N/A')}
- 계획: {episode.get('plan', 'N/A')}
- 결과: {episode.get('score_comment', '성공적으로 완료')}"""
                
                context_parts.append(context_part)
            
            context = "\n\n".join(context_parts)
            
            # RAG 프롬프트 생성
            rag_prompt = f"""다음은 유사한 성공 사례들입니다:

{context}

위 사례들을 참고하여 다음 요청에 대한 최적의 계획을 세워주세요:

사용자 요청: {query}

최적 계획:"""
            
            return rag_prompt
            
        except Exception as e:
            self.logger.error(f"RAG 프롬프트 생성 실패: {e}")
            return f"사용자 요청: {query}\n\n계획을 세워주세요."
    
    def _build_content_text(self, episode_data: Dict) -> str:
        """
        Episode 데이터에서 검색 가능한 텍스트 구성
        
        Args:
            episode_data: Episode 데이터
            
        Returns:
            str: 구성된 텍스트
        """
        content_parts = []
        
        # 사용자 프롬프트
        if episode_data.get('user_prompt'):
            content_parts.append(f"요청: {episode_data['user_prompt']}")
        
        # 계획
        if episode_data.get('plan'):
            content_parts.append(f"계획: {episode_data['plan']}")
        
        # 점수 코멘트
        if episode_data.get('score_comment'):
            content_parts.append(f"결과: {episode_data['score_comment']}")
        
        # 점수
        if episode_data.get('score'):
            content_parts.append(f"점수: {episode_data['score']}/100")
        
        return " | ".join(content_parts)