from .models import SellerNotification


def seller_notifications(request):

    if not request.user.is_authenticated:
        return {}

    unread = SellerNotification.objects.filter(
        seller__user=request.user,
        is_read=False
    ).count()

    return {
        'seller_unread_notifications': unread,
    }
