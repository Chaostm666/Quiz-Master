
class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Catch language switch on any request
        lang = request.GET.get('lang')
        if lang in ['en', 'fr']:
            request.session['lang'] = lang
            
        response = self.get_response(request)
        return response
