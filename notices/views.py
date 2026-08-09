from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Notice


@login_required
def notice_list(request):
    page = Paginator(Notice.objects.filter(is_active=True), 10).get_page(request.GET.get("page"))
    return render(request, "notices/list.html", {"page_obj": page})


@login_required
def notice_detail(request, pk):
    notice = get_object_or_404(Notice, pk=pk, is_active=True)
    return render(request, "notices/detail.html", {"notice": notice})

