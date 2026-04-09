# 벤치마크 테스트 계획

## 1. 테스트 지시사항 (3개)
- Move up 2 times
- Move far up and then move far right
- Move to the goal

## 2. 사용 가능한 모델

| Index | Models |
|-------|--------|
| 0 | gemini-text / gemini-2.0-flash-lite |
| 1 | gemini-text / gemini-2.0-flash |
| 2 | gemini-text / gemini-2.5-flash-lite-preview-06-17 |
| 3 | gemini-text / gemini-2.5-flash |
| 4 | gemini-text / gemini-2.5-pro |
| 5 | aws-bedrock-text / us.anthropic.claude-3-5-haiku-20241022-v1:0 |
| 6 | aws-bedrock-text / us.anthropic.claude-3-5-sonnet-20241022-v2:0 |
| 7 | aws-bedrock-text / us.anthropic.claude-3-5-sonnet-20240620-v1:0 |
| 8 | aws-bedrock-text / us.anthropic.claude-3-7-sonnet-20250219-v1:0 |
| 9 | aws-bedrock-text / us.anthropic.claude-opus-4-20250514-v1:0 |
| 10 | aws-bedrock-text / us.anthropic.claude-sonnet-4-20250514-v1:0 |
| 11 | aws-bedrock-text / us.amazon.nova-lite-v1:0 |
| 12 | aws-bedrock-text / us.amazon.nova-pro-v1:0 |
| 13 | aws-bedrock-text / arn:aws:bedrock:us-east-1:412511581174:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0 |
| 14 | azure-openai-text / gpt-5-chat |
| 15 | azure-openai-text / gpt-4.1-mini |
| 16 | azure-openai-text / gpt-4o |
| 17 | azure-openai-text / gpt-5-mini |
| 18 | azure-openai-text / gpt-5-nano |
| 19 | azure-openai-text / o1-mini |
| 20 | azure-openai-text / o4-mini |
| 21 | azure-other-text / grok-3 |
| 22 | azure-other-text / grok-3-mini |
| 23 | azure-other-text / DeepSeek-V3-0324 |
| 24 | azure-other-text / DeepSeek-R1-0528 |

## 3. MAS 모델 조합

| Node | Index list |
|------|------------|
| Plan | 4,10,14,21 |
| Vali | 4,10,14,21 |
| Scri | 14,21 |

## 4. 싱글 테스트용 모델
- 0, 4, 10, 14, 16, 21

## 5. 테스트 설정
- **시행 횟수**: 각 조합 당 3회
- **사용할 맵 개수**: 3개
- **최악 소요 시간**: 100초 (케이스 당)

## 6. 테스트 케이스 계산

| 테스트 유형 | 총 테스트 케이스 | 케이스 당 토큰 사용량 | 총 토큰 사용량 | 최악 소요 시간(케이스 당) | 예상 소요 시간(최악) |
|------------|------------------|---------------------|----------------|--------------------------|---------------------|
| MAS | 288 | 6,000개 | 172만개 | 100초 | 8시간 |
| Single | 54 | 6,000개 | 32만개 | 100초 | 1.5시간 |
| **Total** | **342** | **6,000개** | **205만개** | **100초** | **9.5시간** |

### 계산 상세
- MAS 테스트 케이스: 3(시행) × 3(지시사항) × 3(맵) × 32(조합) = 288
- Single 테스트 케이스: 3(시행) × 3(지시사항) × 3(맵) × 6(모델) = 162
- 중복 제거 (MAS에 포함된 모델): 162 - 108 = 54
- 총 테스트 케이스: 288 + 54 = 342