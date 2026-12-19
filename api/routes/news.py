from datetime import datetime
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
import re

import httpx
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from api.database import SessionDep
from api.models import NewsArticle, NewsFeedback, Profile
from api.schemas import NewsArticleResponse, NewsFeedbackUpdate

router = APIRouter(prefix="/news", tags=["News"])


FEEDS = [
    ("Мир", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Технологии", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("Наука", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
]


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
    fetched = 0
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for category, feed_url in FEEDS:
            try:
                response = await client.get(feed_url)
                response.raise_for_status()
                for article_data in parse_feed(response.text, category):
                    exists = await session.execute(
                        select(NewsArticle).where(
                            NewsArticle.url == article_data["url"]
                        )
                    )
                    if exists.scalar_one_or_none() is None:
                        session.add(NewsArticle(**article_data))
                        fetched += 1
            except (httpx.HTTPError, ElementTree.ParseError):
                continue

    await session.commit()
    return {"fetched": fetched}


@router.get("/", response_model=list[NewsArticleResponse])
async def get_news(session: SessionDep):
    profile_result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = profile_result.scalar_one_or_none()
    interests = [item.lower() for item in (profile.interests or [])]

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
        haystack = f"{article.title} {article.category} {article.summary or ''}".lower()
        score = sum(
            3
            for interest in interests
            if interest and (interest in haystack or interest in article.category.lower())
        )

        rating = feedback_by_article.get(article.id)
        if rating == "interesting":
            score += 5
            if article.category.lower() in haystack:
                score += 2
        elif rating == "not_interesting":
            score -= 5

        reasons = []
        matched_interests = [
            interest
            for interest in interests
            if interest and interest in haystack
        ]
        if matched_interests:
            reasons.append(
                "соответствует интересу: " + ", ".join(matched_interests[:3])
            )
        if rating == "interesting":
            reasons.append("вам ранее понравилась похожая новость")
        elif rating == "not_interesting":
            reasons.append("понижено после отметки «не интересно»")
        if not reasons:
            reasons.append("показано как актуальная новость категории " + article.category)

        ranked.append((score, article, rating, "; ".join(reasons)))

    def sort_key(item):
        published_at = item[1].published_at
        timestamp = 0
        if published_at is not None:
            try:
                timestamp = published_at.timestamp()
            except (OverflowError, OSError, ValueError):
                timestamp = 0
        return item[0], timestamp

    ranked.sort(key=sort_key, reverse=True)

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
        for score, article, rating, reason in ranked[:30]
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
