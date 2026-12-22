// Entry point: the card's modules in their original order. scripts/bundle.mjs concatenates them in this order into the
// single classic script the card ships as.
import "./card-picker.js";
import "./i18n/nh-card-i18n.js";
import "../scene/scene.js";
import "./card.js";
