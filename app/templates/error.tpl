% include('partials/header.tpl', title='API Error', lang='en', page_class='help-page')
<main>
    <h1>API Error</h1>
    <p><code>{{error['code']}}</code></p>
    <p>{{error['message']}}</p>
% if 'parameter' in error:
    <p>Parameter <code>{{error['parameter']}}</code></p>
% end
</main>
% include('partials/footer.tpl')
