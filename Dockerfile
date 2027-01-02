FROM python:3.12-slim
WORKDIR /opt/eo
COPY README.md pyproject.toml LICENSE ./
COPY egooddball/ egooddball/
RUN python -m pip install --no-cache-dir .
USER 65534:65534
ENTRYPOINT ["egooddball","benchmark"]
CMD ["--suite","all"]
