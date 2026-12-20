import asyncio
from datetime import datetime
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
import re
from threading import BoundedSemaphore

import httpx
from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from database import SessionDep
from models.news import NewsArticle, NewsFeedback
from models.profile import Profile
from schemas.news import NewsArticleResponse, NewsFeedbackUpdate

router = APIRouter(prefix="/news", tags=["News"])


FEEDS = [
    ("Мир", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Технологии", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("Наука", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
]
NEWS_REFRESH_TIMEOUT_SECONDS = 10
NEWS_REFRESH_LOCK = BoundedSemaphore(1)


async def fetch_feed(
    client: httpx.AsyncClient,
    category: str,
    feed_url: str,
) -> tuple[str, str | None, str | None]:
    try:
        response = await client.get(feed_url)
        response.raise_for_status()
        return category, response.text, None
    except httpx.HTTPError as error:
        return category, None, f"Не удалось получить новости: {error}"


def parse_feed(xml_text: str, category: str) -> list[dict]:
    root = ElementTree.fromstring(xml_text)
    articles = []
    for item in root.findall(".//item")[:12]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        description = re.sub(r"<[^>]+>", "", item.findtext("description") or "").strip()
        source = (item.findtext("source") or "BBC News").strip()
        date_text = item.findtext("pubDate")

        published_at = None
        if date_text:
            try:
                published_at = parsedate_to_datetime(date_text)
            except (TypeError, ValueError):
                published_at = None

        if title and link:
            articles.append(
                {
                    "title": title,
                    "source": source,
                    "url": link,
                    "category": category,
                    "published_at": published_at,
                    "summary": description[:500] or None,
                }
            )
    return articles


@router.post("/refresh")
async def refresh_news(session: SessionDep):
    if not NEWS_REFRESH_LOCK.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="Обновление новостей уже выполняется. Попробуйте через несколько секунд.",
            headers={"Retry-After": str(NEWS_REFRESH_TIMEOUT_SECONDS)},
        )

    fetched = 0
    errors = []
    try:
        timeout = httpx.Timeout(NEWS_REFRESH_TIMEOUT_SECONDS)
        limits = httpx.Limits(
            max_connections=len(FEEDS),
            max_keepalive_connections=len(FEEDS),
        )
        async with httpx.AsyncClient(
            timeout=timeout,
            limits=limits,
            follow_redirects=True,
        ) as client:
            try:
                results = await asyncio.wait_for(
                    asyncio.gather(
                        *(fetch_feed(client, category, url) for category, url in FEEDS)
                    ),
                    timeout=NEWS_REFRESH_TIMEOUT_SECONDS,
                )
            except asyncio.TimeoutError:
                results = [
                    (
                        category,
                        None,
                        f"Источник не ответил за {NEWS_REFRESH_TIMEOUT_SECONDS} секунд.",
                    )
                    for category, _ in FEEDS
                ]

        for category, xml_text, fetch_error in results:
            if fetch_error is not None:
                errors.append(
                    {"source": category, "message": fetch_error}
                )
                continue

            try:
                for article_data in parse_feed(xml_text or "", category):
                    exists = await session.execute(
                        select(NewsArticle).where(NewsArticle.url == article_data["url"])
                    )
                    if exists.scalar_one_or_none() is None:
                        session.add(NewsArticle(**article_data))
                        fetched += 1
            except ElementTree.ParseError:
                errors.append(
                    {
                        "source": category,
                        "message": "Источник вернул некорректный RSS.",
                    }
                )

        await session.commit()
        return {"fetched": fetched, "errors": errors}
    finally:
        NEWS_REFRESH_LOCK.release()


@router.get("/", response_model=list[NewsArticleResponse])
async def get_news(session: SessionDep):
    profile_result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = profile_result.scalar_one_or_none()
    profile_interests = profile.interests if profile is not None else []
    interests = [item.lower() for item in (profile_interests or [])]

    articles_result = await session.execute(
        select(NewsArticle).order_by(NewsArticle.published_at.desc())
    )
    articles = articles_result.scalars().all()

    feedback_result = await session.execute(select(NewsFeedback))
    feedback_by_article = {
        feedback.article_id: feedback.rating
        for feedback in feedback_result.scalars().all()
    }

    ranked = []
    for article in articles:
        category = article.category.lower()
        content = f"{article.title} {article.summary or ''}".lower()
        category_matches = [interest for interest in interests if interest in category]
        content_matches = [interest for interest in interests if interest in content]
        rating = feedback_by_article.get(article.id)
        feedback_priority = {
            "interesting": 1,
            "not_interesting": -1,
        }.get(rating, 0)

        if category_matches:
            reason = (
                f"Приоритет выше: категория «{article.category}» совпадает "
                f"с интересом «{category_matches[0]}»."
            )
        elif content_matches:
            reason = (
                f"Приоритет выше новостей без совпадений: содержание связано "
                f"с интересом «{content_matches[0]}»."
            )
        elif interests:
            reason = "Приоритет ниже: новость не совпала с указанными интересами."
        else:
            reason = "Общий приоритет: интересы не указаны."

        if rating == "interesting":
            reason += " Вы отметили эту новость как интересную."
        elif rating == "not_interesting":
            reason += " Позиция снижена по вашей отметке «не интересно»."

        timestamp = 0.0
        if article.published_at is not None:
            try:
                timestamp = article.published_at.timestamp()
            except (OverflowError, OSError, ValueError):
                timestamp = 0.0

        ranked.append(
            (
                bool(category_matches),
                bool(category_matches or content_matches),
                feedback_priority,
                timestamp,
                article,
                rating,
                reason,
            )
        )

    ranked.sort(key=lambda item: item[:4], reverse=True)

    return [
        NewsArticleResponse(
            id=article.id,
            title=article.title,
            source=article.source,
            url=article.url,
            category=article.category,
            published_at=article.published_at,
            summary=article.summary,
            reason=reason,
            rating=rating,
        )
        for _, _, _, _, article, rating, reason in ranked[:30]
    ]


@router.put("/{article_id}/feedback")
async def set_news_feedback(
    article_id: int,
    feedback_data: NewsFeedbackUpdate,
    session: SessionDep,
):
    article_result = await session.execute(
        select(NewsArticle).where(NewsArticle.id == article_id)
    )
    if article_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404)

    result = await session.execute(
        select(NewsFeedback).where(NewsFeedback.article_id == article_id)
    )
    feedback = result.scalar_one_or_none()
    if feedback is None:
        feedback = NewsFeedback(
            article_id=article_id,
            rating=feedback_data.rating,
        )
        session.add(feedback)
    else:
        feedback.rating = feedback_data.rating

    await session.commit()
    return {"article_id": article_id, "rating": feedback_data.rating}


@router.delete("/feedback")
async def reset_news_feedback(session: SessionDep):
    result = await session.execute(delete(NewsFeedback))
    await session.commit()
    return {"deleted": result.rowcount or 0}
