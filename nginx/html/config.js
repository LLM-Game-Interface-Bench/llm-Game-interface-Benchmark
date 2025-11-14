// Unity WebGL URL interceptor - simple on/off switch
(function() {
    'use strict';
    
    let interceptEnabled = true;
    
    const originalFetch = window.fetch;
    const originalXHROpen = XMLHttpRequest.prototype.open;
    
    function redirectToLocalhost(url) {
        if (typeof url === 'string' && interceptEnabled) {
            const urlObj = new URL(url, window.location.origin);
            urlObj.hostname = 'localhost';
            urlObj.protocol = 'http:';
            return urlObj.toString();
        }
        return url;
    }
    
    // Override fetch
    window.fetch = function(input, init) {
        const url = typeof input === 'string' ? input : input.url;
        const newUrl = redirectToLocalhost(url);
        if (interceptEnabled && url !== newUrl) {
            console.log(`FETCH: ${url} -> ${newUrl}`);
        }
        
        if (typeof input === 'string') {
            return originalFetch.call(this, newUrl, init);
        } else {
            const newRequest = new Request(newUrl, input);
            return originalFetch.call(this, newRequest, init);
        }
    };
    
    // Override XMLHttpRequest.open
    XMLHttpRequest.prototype.open = function(method, url, async, user, password) {
        const newUrl = redirectToLocalhost(url);
        if (interceptEnabled && url !== newUrl) {
            console.log(`XHR: ${url} -> ${newUrl}`);
        }
        return originalXHROpen.call(this, method, newUrl, async, user, password);
    };
    
    // Global functions
    window.updateTargetServer = function(target) {
        interceptEnabled = (target === 'localhost');
        console.log(`Interception ${interceptEnabled ? 'enabled' : 'disabled'}`);
    };
    
    window.disableInterception = function() {
        interceptEnabled = false;
        console.log('Interception disabled - using original server');
    };
    
})();