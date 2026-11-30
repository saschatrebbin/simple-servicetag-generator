% include('partials/header.tpl', title=entry['name'] + ' - API Help', lang='en', page_class='help-page')
<main>
    <nav aria-label="API help"><a href="/help.html">All API functions</a></nav>
    <h1>{{entry['name']}}</h1>
    <p>{{entry['summary']}}</p>
    <p><strong>Route:</strong> <code>{{entry['method']}} {{entry['path']}}</code></p>
% if entry.get('aliases'):
    <h2>Alternative routes</h2>
    <ul>
% for alias in entry['aliases']:
        <li><code>{{entry['method']}} {{alias}}</code></li>
% end
    </ul>
% end
    <h2>Parameters</h2>
% if entry['parameters']:
    <ul class="help-parameters">
% for name, parameter in entry['parameters'].items():
        <li>
            <h3><code>{{name}}</code></h3>
% if 'description' in parameter:
            <p>{{parameter['description']}}</p>
% end
            <p>
% if 'type' in parameter:
                <strong>Type:</strong> <code>{{parameter['type']}}</code>
% end
% if 'default' in parameter:
                &nbsp; <strong>Default:</strong> <code>{{format_value(parameter['default'], ensure_ascii=False)}}</code>
% end
% if 'minimum' in parameter:
                &nbsp; <strong>Minimum:</strong> <code>{{parameter['minimum']}}</code>
% end
% if 'maximum' in parameter:
                &nbsp; <strong>Maximum:</strong> <code>{{parameter['maximum']}}</code>
% end
% if 'max_length' in parameter:
                &nbsp; <strong>Maximum length:</strong> <code>{{parameter['max_length']}}</code>
% end
            </p>
        </li>
% end
    </ul>
% else:
    <p>No query parameters.</p>
% end
    <h2>Output formats</h2>
    <ul>
% for output_format in entry['generator_formats']:
        <li><code>{{output_format}}</code></li>
% end
    </ul>
% if entry['examples']:
    <h2>Examples</h2>
    <ul class="help-examples">
% for example in entry['examples']:
        <li>{{example['description']}}<br><code>{{entry['method']}} {{example['request']}}</code></li>
% end
    </ul>
% end
% if entry.get('notes'):
    <h2>Notes</h2>
    <ul>
% for note in entry['notes']:
        <li>{{note}}</li>
% end
    </ul>
% end
</main>
% include('partials/footer.tpl')
