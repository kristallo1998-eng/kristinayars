// force-catalog.js - Forces catalog to show on separate page
// This script ensures catalog opens on separate page when menu items are clicked

// Wait for page to load, then check hash
setTimeout(function() {
    // Check if we're on a page where catalog should show
    var hash = window.location.hash;
    
    // If hash is #catalog, show the catalog
    if (hash === '#catalog') {
        var catalogSection = document.getElementById('catalog');
        if (catalogSection) {
            catalogSection.style.display = 'block';
            document.body.classList.add('catalog-view');
        }
    }
}, 1000);

// Also, make sure any future hash changes trigger the show
window.addEventListener('hashchange', function() {
    var hash = window.location.hash;
    if (hash === '#catalog') {
        var catalogSection = document.getElementById('catalog');
        if (catalogSection) {
            catalogSection.style.display = 'block';
            document.body.classList.add('catalog-view');
        }
    }
});
