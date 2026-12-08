FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app/src TZ=Africa/Cairo
WORKDIR /app
COPY src ./src
COPY data ./data
RUN mkdir -p output
# الافتراضي: تشغيل يومي مجدول. للتشغيل مرة واحدة: docker run ... --once
ENTRYPOINT ["python", "-m", "sheets_report_agent"]
CMD ["--schedule"]
