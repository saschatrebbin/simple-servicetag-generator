% include('partials/header.tpl', title='Generated Password', lang='en', page_class='password-page')
    <h1>Generated Password</h1>
% if meta['count'] > 1:
    <p class="meta">{{meta['count']}} passwords</p>
% end
% for item in data:
    <div class="password">{{item['password']}}</div>
% end
% include('partials/footer.tpl')
