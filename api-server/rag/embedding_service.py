# 임베딩 서비스 - 텍스트를 벡터로 변환
"""
EmbeddingService: 텍스트를 벡터로 변환하는 서비스

주요 기능:
- 텍스트 → 벡터 변환
- 배치 처리 지원
- 다양한 임베딩 모델 지원
"""

from typing import List, Optional
import logging

class EmbeddingService:
    """텍스트 임베딩 생성 서비스"""
    
    def __init__(self, model_name: str = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'):
        """
        임베딩 서비스 초기화
        
        Args:
            model_name: 사용할 임베딩 모델명
        """
        self.model_name = model_name
        self.logger = logging.getLogger(__name__)
        self._model = None  # 지연 로딩
    
    def _load_model(self):
        """모델 지연 로딩"""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name)
                self.logger.info(f"임베딩 모델 로드 완료: {self.model_name}")
            except ImportError:
                self.logger.error("sentence-transformers 라이브러리가 설치되지 않았습니다")
                raise ImportError("pip install sentence-transformers 필요")
            except Exception as e:
                self.logger.error(f"모델 로드 실패: {e}")
                raise
    
    def encode_text(self, text: str) -> List[float]:
        """
        단일 텍스트를 벡터로 변환
        
        Args:
            text: 변환할 텍스트
            
        Returns:
            List[float]: 임베딩 벡터
        """
        if not text or not text.strip():
            return []
        
        try:
            self._load_model()
            embedding = self._model.encode(text, convert_to_tensor=False)
            return embedding.tolist()
        except Exception as e:
            self.logger.error(f"텍스트 임베딩 생성 실패: {e}")
            raise
    
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        여러 텍스트를 배치로 벡터 변환
        
        Args:
            texts: 변환할 텍스트 리스트
            
        Returns:
            List[List[float]]: 임베딩 벡터 리스트
        """
        if not texts:
            return []
        
        # 빈 텍스트 필터링
        valid_texts = [text for text in texts if text and text.strip()]
        if not valid_texts:
            return []
        
        try:
            self._load_model()
            embeddings = self._model.encode(valid_texts, convert_to_tensor=False)
            return embeddings.tolist()
        except Exception as e:
            self.logger.error(f"배치 임베딩 생성 실패: {e}")
            raise
    
    def get_embedding_dimension(self) -> int:
        """
        임베딩 벡터 차원 반환
        
        Returns:
            int: 벡터 차원 수
        """
        try:
            self._load_model()
            return self._model.get_sentence_embedding_dimension()
        except Exception as e:
            self.logger.error(f"임베딩 차원 조회 실패: {e}")
            return 384  # 기본값