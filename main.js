/* Railway Control Room Custom CSS */

/* Hide scrollbar for cleaner look */
.scrollbar-hide::-webkit-scrollbar {
    display: none;
}
.scrollbar-hide {
    -ms-overflow-style: none;
    scrollbar-width: none;
}

/* Custom scrollbar for some areas */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: #1a1a1a;
}
::-webkit-scrollbar-thumb {
    background: #333;
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: #00ff88;
}

/* Toggle Switch CSS (for settings) */
.toggle-checkbox:checked {
    right: 0;
    border-color: #00ff88;
}
.toggle-checkbox:checked + .toggle-label {
    background-color: #00ff88;
}
.toggle-checkbox {
    right: 0;
    border-color: #444;
}
.toggle-label {
    background-color: #444;
}

/* Image grid zoom hover effect */
.incident-card-img {
    transition: transform 0.5s cubic-bezier(0.165, 0.84, 0.44, 1);
}
.incident-card:hover .incident-card-img {
    transform: scale(1.05);
}
