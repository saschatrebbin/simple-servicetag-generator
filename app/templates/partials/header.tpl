<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{title}}</title>
    <style>
        body { font-family: Arial, sans-serif; color: #333; }
        .nanoid, .password-page { text-align: center; margin-top: 50px; }
        .identifier { margin: 3em auto; max-width: 70em; padding: 0 1em; }
        .nanoid h1 { margin-bottom: 0.25em; }
        .meta { font-size: 0.85em; color: #555; margin-bottom: 1.5em; }
        .id-value, .identifier-value, .password { white-space: pre-wrap; overflow-wrap: anywhere; }
        .id-value, .identifier-value { font-family: monospace; }
        .id-value { font-size: 1.2em; }
        .id-list { list-style: none; padding: 0; display: block; width: fit-content; margin: 1em auto; text-align: left; }
        .id-list li { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75em;
                      padding: 0.4em 0.6em; border-bottom: 1px solid #eee; }
        .id-list li:last-child { border-bottom: none; }
        .identifier li { padding: .7em 0; }
        .password-row { margin: 0.6em 0; }
        .copy-btn { cursor: pointer; margin: 0.2em; padding: 0.5em 0.75em; font-size: 0.95rem;
                    border: 1px solid #888; border-radius: 4px; background: #f5f5f5; color: #333; }
        .copy-btn:hover { background: #e0e0e0; }
        .copy-btn:focus-visible { outline: 3px solid #1455a3; outline-offset: 2px; }
        .copy-all { margin-top: 1.2em; padding: 0.6em 1.2em; }
        .copy-btn.copy-success { background: #d4edda; color: #155724; }
        /* The button already displays success. Keep its live region available to screen readers. */
        .copy-feedback:not(.copy-error) { position: absolute; width: 1px; height: 1px;
                                          clip-path: inset(50%); overflow: hidden; }
        .copy-error { display: block; color: #9c2018; margin: 0.4em 0; }
        .single-box, .password { font-size: 1.5em; padding: 0.75em; background: #f5f5f5;
                                 display: inline-block; border-radius: 5px; max-width: 100%;
                                 box-sizing: border-box; vertical-align: middle; }
        .help-page { margin: 2em auto; max-width: 70em; padding: 0 1em; line-height: 1.5; }
        .help-page code { overflow-wrap: anywhere; word-break: break-word; }
        .help-page .help-overview { list-style: none; padding: 0; }
        .help-page .help-entry { background: #f5f5f5; border-radius: 5px;
                                 margin: 1em 0; padding: 1em; }
        .help-page .help-entry h2 { margin-top: 0; }
        .help-page .help-parameters li, .help-page .help-examples li { margin-bottom: 1em; }
        .catalogue { overflow-wrap: anywhere; }
        .catalogue nav { display: flex; flex-wrap: wrap; gap: .5em 1em; }
        .catalogue table { border-collapse: collapse; width: 100%; margin: 1.5em 0; }
        .catalogue th, .catalogue td { padding: .5em; border-bottom: 1px solid #ddd; text-align: left; }
        .catalogue thead { background: #f5f5f5; }
        .catalogue td[lang] { white-space: pre-wrap; }
        .catalogue dl { display: grid; grid-template-columns: auto 1fr; gap: .25em 1em; }
        .catalogue dt { font-weight: bold; }
        .catalogue dd { margin: 0; }
        @media (max-width: 32em) {
            .catalogue th, .catalogue td { padding: .4em .2em; font-size: .9em; }
        }
    </style>
</head>
<body class="{{page_class}}">
