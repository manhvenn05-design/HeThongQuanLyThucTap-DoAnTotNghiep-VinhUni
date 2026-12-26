from django.shortcuts import render
from django.core.paginator import Paginator
from django.http import Http404

from core.public_news import NEWS


def home_view(request):
    """Trang mở đầu công khai của hệ thống quản lý thực tập."""
    return render(request, 'home.html', {
        'featured_news': NEWS[0], 'latest_news': NEWS[1:4],
        'more_news': NEWS[4:10], 'spotlight_news': NEWS[10:14],
        'news_count': len(NEWS),
    })


def news_list_view(request):
    """Danh sách tin công khai có phân trang."""
    page = Paginator(NEWS, 6).get_page(request.GET.get('page'))
    return render(request, 'news/list.html', {'page': page})


def news_detail_view(request, slug):
    """Trang tóm tắt tin, điều hướng bài trước/sau và liên kết nguồn gốc."""
    for index, article in enumerate(NEWS):
        if article['slug'] == slug:
            return render(request, 'news/detail.html', {
                'article': article,
                'previous_article': NEWS[index - 1] if index > 0 else None,
                'next_article': NEWS[index + 1] if index + 1 < len(NEWS) else None,
            })
    raise Http404('Không tìm thấy tin tức')
