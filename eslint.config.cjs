module.exports = [{
  languageOptions: {
    ecmaVersion: "latest", sourceType: "script",
    globals: { document: "readonly", window: "readonly", fetch: "readonly", customElements: "readonly", URL: "readonly", URLSearchParams: "readonly", navigator: "readonly", console: "readonly", setTimeout: "readonly", clearTimeout: "readonly", qrcode: "readonly" }
  },
  rules: { "no-undef": "error", "no-unused-vars": "warn", "no-unreachable": "error", "no-constant-condition": "error", "eqeqeq": "warn", "no-duplicate-case": "error" }
}];
