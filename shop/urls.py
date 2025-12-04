from django.urls import path
from . import views
from django.urls import path, include
from . import views_auth
from . import views_totp
from django.contrib import admin
from .views import reverse_geocode
from . import views  







app_name = 'shop'

urlpatterns = [
    path('', views.login, name='login'),  # Login page at root URL '/'
    path('index/', views.index, name='index'),  # Main page after login (protected by login_required)
    path('index1/', views.index1, name='index1'),
    path('index2/', views.index2, name='index2'),

    # Product categories
    path('skincare/', views.skincare, name='skincare'),
    path('product-details/<int:product_id>/', views.product_details, name='product_details'),
    path('haircare/', views.haircare, name='haircare'),
    path('makeup/', views.makeup, name='makeup'),
    path('fragrances/', views.fragrances, name='fragrances'),
    path('mom/', views.mom, name='mom'),
    path('lifestyle/', views.lifestyle, name='lifestyle'),
    path('hygiene/', views.hygiene, name='hygiene'),
    path('anklets/', views.anklets_view, name='anklets'),
    path('bracelet/', views.bracelet_view, name='bracelet'),
    path('earring/', views.Earrings_view, name='earring'),
    path('male_jewellery/', views.male_jewellery, name='male_jewellery'),
    path('female_jewellery/', views.female_jewellery, name='female_jewellery'),
    path('Rings/', views.Rings, name='Rings'),
    path('personalized/', views.personalized, name='personalized'),
    path('Nosepin/', views.Nosepin, name='Nosepin'),
    
    
    
    

  # ---- Forgot Password Routes ----
path("forgot-password/", views.forgot_password_page, name="forgot_password"),
path("forgot-password/send-otp/", views.send_reset_otp, name="forgot_password_send_otp"),
path("forgot-password/verify-otp/", views.verify_reset_otp, name="forgot_password_verify_otp"),
path("forgot-password/reset/", views.reset_password, name="forgot_password_reset"),







    # Cart and checkout
    path('cart/', views.cart, name='cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
     path('remove-from-cart/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/', views.update_cart, name='update_cart'),
   # Authentication pages
path("signup/", views.signup, name="signup"),
path("send_otp_signup/", views.send_otp_signup, name="send_otp_signup"),
path("verify_otp_signup/", views.verify_otp_signup, name="verify_otp_signup"),
path("check_user_exists/", views.check_user_exists, name="check_user_exists"),
path("api/reverse-geocode/", views.reverse_geocode, name="reverse_geocode"),







    # Admin page
    path('admin/', views.admin, name='admin'),
    
    path('rider/', views.rider, name='rider'),
    path("rider/dashboard/", views.rider_dashboard, name="rider_dashboard"),
     path("rider/signup/", views.ridersignup, name="ridersignup"),
      path('rider_logout/', views.rider_logout, name='rider_logout'),


    # Order tracking
    path('tracking/<int:order_id>/', views.tracking, name='tracking'),
    path("csrf-test/", views.test_csrf, name="csrf_test"),
    
    
    
    #Account 
      path('Account/', views.Account, name='Account'),
      path('orders/', views.orders, name='orders'),
      path('order/<int:order_id>/', views.order_details, name='order_details'), 
      path('wishlist/', views.wishlist_view, name='wishlist'),
      path('giftcards/', views.giftcards, name='giftcards'),
      path('help/', views.help , name='help'),
      path('refund/', views.refund, name='refund'),
      path('addresses/', views.addresses, name='addresses'),
      path('profile/', views.profile, name='profile'),
      path('rewards/', views.rewards, name='rewards'),
      path('payment_management/', views.payment_management, name='payment_management'),
      path("receipt/<int:order_id>/", views.download_payment_receipt, name="download_receipt"),
       
      path('suggest/', views.suggest_products, name='suggest'),
      path('delete-account/', views.delete_account, name='delete_account'),
      path('logout', views.logout, name='logout'),
      path('payments/<int:order_id>/', views.payments, name='payments'),
      path("toggle-wishlist/", views.toggle_wishlist, name="toggle_wishlist"),
      path('buy-now/', views.checkout_single, name='buy_now'),
      path("checkout/buy-now/<int:product_id>/", views.buy_now_checkout, name="buy_now_checkout"),

      
      
      
      
      path('checkout/', views.checkout_cart, name='checkout'),  # 🛒 Cart checkout
      path('checkout/<int:product_id>/', views.checkout_single, name='buy_now'),  
      path('skincare/search/', views.skincare_search, name='skincare_search'),
      path('Aboutus/', views.Aboutus, name='Aboutus'),
      
      
      
    path('Footer/', views.Footer, name='Footer'),
    path('joinus/', views.joinus, name='joinus'),
    path('shipping/', views.shipping, name='shipping'),
    path('returns/', views.returns, name='returns'),
    path('privacy/', views.privacy, name='privacy'),
    path('reviews/', views.customer_reviews, name='customer_reviews'),
    path("send-otp/<int:order_id>/", views.send_otp, name="send_otp"),
    path("verify-otp/<int:order_id>/", views.verify_otp, name="verify_otp"),
    path('rider/dashboard/pickup/<int:order_id>/', views.rider_pickup, name='rider_pickup'),
    path('rider/dashboard/send-delivery-otp/<int:order_id>/', views.send_delivery_otp, name='send_delivery_otp'),
    path('rider/dashboard/verify-delivery/<int:order_id>/', views.verify_delivery, name='verify_delivery'),
    path('rider/delivery-failed/<int:order_id>/', views.delivery_failed, name='delivery_failed'),
    path('update-status/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('invoice/<int:order_id>/', views.generate_invoice, name='generate_invoice'),
    path('support/', views.support_help, name='support'),
    path('support/', include('support.urls', namespace='support')),
    path("order/<int:order_id>/cancel/", views.cancel_order, name="cancel_order"),
    path("order/<int:order_id>/return/", views.return_request, name="return_request"),
    path("order-item/<int:order_item_id>/product_review/", views.product_review, name="product_review"),
    path("order/<int:order_id>/rider-review/", views.rider_review, name="rider_review"),
    path('order/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    path('order/<int:order_id>/return/', views.return_order, name='return_order'),
    path('order/<int:order_id>/replace/', views.replace_order, name='replace_order'),
    path("order/<int:order_id>/submit_combined_review/", views.submit_combined_review, name="submit_combined_review"),
    path("order/<int:order_id>/replacement/", views.request_replacement, name="request_replacement"),
    path('orders/<int:order_id>/', views.payments, name='orders'),
    
    path('api/suggested-products/', views.suggested_products_api, name='api_suggested_products'),
    path('api/suggested-products/<int:product_id>/', views.suggested_products_api, name='api_suggested_products_for_product'),
    
    path('api/add-to-cart-bulk/', views.add_to_cart_bulk, name='api_add_to_cart_bulk'),
    path("api/add-to-cart/", views.add_to_cart_api, name="add_to_cart_api"),
    path("api/cart-status/", views.cart_status, name="cart_status"),
    path('api/dynamic-suggestions/', views.dynamic_suggestions_api, name='api_dynamic_suggestions'),
    # urls.py
    path("refund/unipick/<int:order_id>/", views.refund_unipick_cash, name="refund_unipick_cash"),
    path("rider/update-refund-status/<int:refund_id>/", views.update_refund_status, name="update_refund_status"),
    
    path("send-refund-otp/<int:refund_id>/", views.send_refund_otp, name="send_refund_otp"),
    path("verify-refund-otp/<int:refund_id>/", views.verify_refund_otp, name="verify_refund_otp"),
    
    
    path("fcm/subscribe/", views.fcm_subscribe, name="fcm_subscribe"),
    path("fcm/send-test/", views.fcm_send_test, name="fcm_send_test"),
    path("fcm/send-topic/", views.fcm_send_topic, name="fcm_send_topic"),
    path("notifications/", views.notifications, name="notifications"),
    path("api/search/", views.api_search, name="api_search"),
    path('product/<int:product_id>/', views.product_details_page, name='product_details'),
    path('category-search/', views.category_live_search, name='category_live_search'),
    
    
    

path("remove-from-wishlist/<int:pk>/", views.remove_from_wishlist)


 


    

]
   
   










