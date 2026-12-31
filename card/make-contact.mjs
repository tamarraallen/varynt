// Rewrites contact.vcf (the "Save contact" file) from config.js, for both sides of the card.
// Run: node card/make-contact.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import vm from 'node:vm';

for (const side of ['./', 'influencer/']) {
  const at = (f) => new URL(f, new URL(side, import.meta.url));
  const box = { window: {} };
  vm.runInNewContext(readFileSync(at('config.js'), 'utf8'), box);
  const c = box.window.CARD;
  const esc = (s = '') => s.replace(/[\\,;]/g, '\\$&');
  // vCard lines may not be longer than 75 characters; the rest goes on lines starting with a space
  const fold = (l) => l.match(/^.{1,75}|.{1,74}/g).join('\r\n ');

  const lines = [
    'BEGIN:VCARD', 'VERSION:3.0',
    `N:${[c.lastName, c.firstName, c.middleName, c.prefix, ''].map(esc).join(';')}`,
    `FN:${esc(c.name)}`,
    `ORG:${esc(c.company)}`,
    `TITLE:${esc(c.role.split(',')[0])}`,
    c.phone && `TEL;TYPE=WORK,VOICE:${c.phone}`,
    c.email && `EMAIL;TYPE=INTERNET,WORK:${c.email}`,
    c.website && `URL;TYPE=WORK:${c.website}`,
    c.linkedin && `X-SOCIALPROFILE;TYPE=linkedin:${c.linkedin}`,
    c.instagram && `X-SOCIALPROFILE;TYPE=instagram:${c.instagram}`,
    c.community && `NOTE:${esc('Join the community: ' + c.community)}`,
    c.booking && `NOTE:${esc('Book a call: ' + c.booking)}`,
    `PHOTO;ENCODING=b;TYPE=JPEG:${readFileSync(at('img/contact.jpg')).toString('base64')}`,
    'END:VCARD',
  ].filter(Boolean);
  writeFileSync(at('contact.vcf'), lines.map(fold).join('\r\n') + '\r\n');
  console.log(side + 'contact.vcf written');
}
