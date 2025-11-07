FROM frolvlad/alpine-glibc:alpine-3.18
COPY ./build .
EXPOSE 8001
RUN chmod +x ./build.x86_64
CMD ./build.x86_64 -batchmode -nographics