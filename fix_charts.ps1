$content = Get-Content "nginx\html\index.html" -Raw
$content = $content -replace "(?s)        function createSuccessChart\(stats\) \{.*?\n        \}", ""
$content = $content -replace "(?s)        function createAgentChart\(stats\) \{.*?\n        \}", ""
$content = $content -replace "(?s)        function createModelChart\(stats\) \{.*?\n        \}", ""
$content = $content -replace "(?s)        function createScatterChart\(stats\) \{.*?\n        \}", ""
$content | Set-Content "nginx\html\index.html"