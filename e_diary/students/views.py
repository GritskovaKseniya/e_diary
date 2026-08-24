from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie

from core.decorators import group_required


@ensure_csrf_cookie
@login_required
@group_required('admin', 'teacher')
def main(request):
    return render(request, 'students/index.html')
