1. 지시사항 (3 개)

   ㄴ Move up 2 times
  
   ㄴ Move far up and then move far right
  
   ㄴ Move to the goal

2. 번호/사용 가능 한 모델
 
| Index  | Models |
| ------------- | ------------- |
| 0 | gemini-text / gemini-2.0-flash-lite|
|1| gemini-text / gemini-2.0-flash|
|2| gemini-text / gemini-2.5-flash-lite-preview-06-17|
|3| gemini-text / gemini-2.5-flash|
|4| gemini-text / gemini-2.5-pro|
|5| aws-bedrock-text / us.anthropic.claude-3-5-haiku-20241022-v1:0|
|6| aws-bedrock-text / us.anthropic.claude-3-5-sonnet-20241022-v2:0|
|7| aws-bedrock-text / us.anthropic.claude-3-5-sonnet-20240620-v1:0|
|8| aws-bedrock-text / us.anthropic.claude-3-7-sonnet-20250219-v1:0|
|9| aws-bedrock-text / us.anthropic.claude-opus-4-20250514-v1:0|
|10| aws-bedrock-text / us.anthropic.claude-sonnet-4-20250514-v1:0|
|11| aws-bedrock-text / us.amazon.nova-lite-v1:0|
|12| aws-bedrock-text / us.amazon.nova-pro-v1:0|
|13| aws-bedrock-text / arn:aws:bedrock:us-east-1:412511581174:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0|
|14| azure-openai-text / gpt-5-chat|
|15| azure-openai-text / gpt-4.1-mini|
|16| azure-openai-text / gpt-4o|
|17| azure-openai-text / gpt-5-mini|
|18| azure-openai-text / gpt-5-nano|
|19| azure-openai-text / o1-mini|
|20| azure-openai-text / o4-mini|
|21| azure-other-text / grok-3|
|22| azure-other-text / grok-3-mini|
|23| azure-other-text / DeepSeek-V3-0324|
|24| azure-other-text / DeepSeek-R1-0528|

3. 각 노드에 사용할 모델 조합 MAS

  a.
  | Node | Index list |
  |------|------------|
  | Plan | 4,10,14,21 |
  | Vali | 4,10,14,21 |
  | Scri | 14,21       |

  b.
  | Node | Index list |
  |------|------------|
  | Plan | 0,16       |
  | Vali | 4,10,14,21 |
  | Scri | 0,16       |

  c.
  | Node | Index list |
  |------|------------|
  | Plan | 4,10,14,21 |
  | Vali | 0,16       |
  | Scri | 0,16       |

4. 싱글 테스트용 모델

   ㄴ 0,4,10,14,16,21
   
5. 시행 횟수

   ㄴ 각 조합 당 3회

6. 사용할 맵 갯수

   ㄴ 3개

* 비용 표

  | 테스트 유형 | 총 테스트 케이스 | 평균 토큰 사용량(케이스 당) | 최악 소요 시간(케이스 당) | 예상 총 토큰 수 | 예상 소요 시간(최악) |
  |------------|------------------|----------------------------|--------------------------|-----------------|--------------------|
  |   Full     |      1890         |          5000개             |           100초          |     945만개(15 USD) |    52시간      |
  |   Simple   |       324       |5000개|100초 |171만개(3 USD)|10시간|


* 테스트 케이스 당 평균 토큰 사용량(개) = 5000
* 테스트 케이스 당 평균 소요 시간(초) = 20
* 테스트 케이스 당 최악 소요 시간(초) = 100
  
* 테스트 케이스 갯수 (MAS) =  3*3*3*(32+16+16) = 1728
* 테스트 케이스 갯수 (Single) = 3*3*3*6 = 162
* 예상 사용 총 토큰 수 = 9450000 토큰 (15 USD)
* 예상 소요 시간 = 최악 52 시간

*간소화 시, 시행 횟수 3 -> 1, MAS용 모델 선정 b) c) 유형 제외
* 테스트 케이스 갯수 (MAS) =  1*3*3*32 = 288
* 테스트 케이스 갯수 (Single) = 1*3*3*6 - 18= 36 (어차피 MAS에 중복하는 경우 2개 존재)

* 예상 사용 총 토큰 수 = 1710000 토큰 (3 USD)
* 예상 소요 시간 = 최악 10 시간
