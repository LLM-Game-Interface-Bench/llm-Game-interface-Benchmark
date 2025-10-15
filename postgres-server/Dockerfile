# 1. 공식 PostgreSQL 이미지를 베이스로 사용
# "alpine" 태그는 이미지가 더 가볍다
FROM postgres:13-alpine

# 2. 초기 데이터베이스 설정 스크립트를 컨테이너에 복사
# /docker-entrypoint-initdb.d/ 디렉터리에 복사된 스크립트(.sh, .sql)는
# 컨테이너가 처음 실행될 때 자동으로 실행됩니다.
COPY ./init-db.sh /docker-entrypoint-initdb.d/
RUN chmod +x /docker-entrypoint-initdb.d/init-db.sh
