// The AI Twinfluencer side of the card. Everything you might want to change is in this file.
// Leave a link as "" to hide it. After changing name, phone, email or links,
// run:  node card/make-contact.mjs   (it rewrites contact.vcf for "Save contact")
window.CARD = {
  name: 'Dr. Tamarra R. Allen',
  firstName: 'Tamarra',
  middleName: 'R.',
  lastName: 'Allen',
  prefix: 'Dr.',
  role: 'Creator of the AI Twinfluencer™',
  company: 'Xenfinity LLC',
  city: '',

  phone: '+14709712962',
  email: 'support@xenfinityai.com',
  community: 'https://www.skool.com/faceless-ai-brand-community-4268',
  instagram: 'https://www.instagram.com/tamarraallen',
  linkedin: 'https://www.linkedin.com/in/tamarraallen',

  // the other side of the card
  flip: { label: 'Flip to Xenfinity', href: '../index.html' },

  hologram: {
    image: 'img/hologram.webp', // cut-out picture with a clear background
    // Optional talking clip. An MP4 with the colour picture on the top half and
    // its black-and-white cut-out mask on the bottom half. "" = use the picture.
    idleVideo: '',
    greetingVideo: '', // plays with its own sound in place of audio/greeting.mp3
    fullBody: true,    // true = feet stand on the disc, false = floats above it
  },

  greeting: {
    id: 'greeting',
    audio: 'audio/greeting.mp3',
    text: "Hi, I'm Dr. Tamarra, creator of the AI Twinfluencer. I teach you how to build a faceless AI brand, even if you're not techy. Tap a question.",
  },
  questions: [
    {
      id: 'twin',
      ask: 'What is an AI Twinfluencer?',
      audio: 'audio/twin.mp3',
      text: "It's your AI twin. It makes content in your voice, so you can show up online without being on camera.",
    },
    {
      id: 'learn',
      ask: 'What will I learn?',
      audio: 'audio/learn.mp3',
      text: 'How to create your AI brand step by step, set up content for Instagram, YouTube, and TikTok, and turn what you know into digital products.',
    },
    {
      id: 'start',
      ask: 'Where do I start?',
      audio: 'audio/start.mp3',
      text: "Save my contact first. Then tap Join the community. It's free to join, and we have live workshops where you can ask me questions.",
    },
  ],
};
