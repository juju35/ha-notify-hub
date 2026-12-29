// Entry point: the card's modules in their original order. scripts/bundle.mjs concatenates them in this order into the
// single classic script the card ships as.
import "./i18n/nh-panel-i18n.js";
import "../scene/scene.js";
import "./base.js";
import "./scenes.js";
import "./folded-top-bar.js";
import "./fold.js";
import "./phone.js";
import "./extras.js";
import "./migrate.js";
import "./keep-drawn.js";
import "./panel.js";
