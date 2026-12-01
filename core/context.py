def globals(request):
    u = request.user
    return {'unread_count': u.notifications.filter(read=False).count() if u.is_authenticated else 0}
