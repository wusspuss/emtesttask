A sample DRF project demonstrating  user authentication and access control. 
User account actions: register, login, logout, delete. 
User can manage rental offers.  
A rental offer has an owner who can edit or delete it, 
or share access to it with other users ("co-hosts"). A co-host can edit an offer but not delete it or change who can access it.

Authentication is done using JWT, not reusing the existing django-rest-framework-simplejwt, instead implementing an ad-hoc DRF `Authentication` class that stores the token in a cookie. 
The API is nicely browseable thanks to DRF's browsable API.

![screenshots](screenshots/api_root.png)
![screenshots](screenshots/offer_list.png)
![screenshots](screenshots/offer_form.png)