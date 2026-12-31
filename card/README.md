# Hologram business card

A web page that opens when someone taps your NFC card. No build step: this folder is the whole site.

It has two sides, each with its own address, and a link at the bottom that flips to the other:

- **Xenfinity (blue):** this folder, `config.js`. Opens at your site address.
- **AI Twinfluencer (purple-pink):** `influencer/`, `influencer/config.js`. Opens at your site address plus `/influencer/`.

Both sides share `card.js` and `card.css`; the pink colours are the `.pink` block in `card.css`.

- **Change details, links or questions:** edit that side's `config.js`, then run `node card/make-contact.mjs` to update the "Save contact" files.
- **Change what a voice line says:** replace the MP3 in `audio/`, change the matching `text` in `config.js`, and delete that line's entry in `voice.js` (captions then run at an even pace).
- **Add a talking clip:** set `idleVideo` or `greetingVideo` in `config.js`. The clip needs the colour picture on the top half and its black-and-white cut-out mask on the bottom half. Set `fullBody: true` for a head-to-toe clip.
- **Hosting:** upload this folder to any host with a secure (https) address. The camera only works on https. `_headers` is for Netlify.
- **NFC card:** with an app such as NFC Tools, choose Write, Add a record, URL, paste that side's address, then hold the phone to a blank NTAG213 or NTAG215 card.

Font: Lexend, under the SIL Open Font License (`lexend-LICENSE.txt`).
