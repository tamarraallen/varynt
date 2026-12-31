// The Xenfinity side of the card. Everything you might want to change is in this file.
// Leave a link as "" to hide it. After changing name, phone, email or links,
// run:  node card/make-contact.mjs   (it rewrites contact.vcf for "Save contact")
window.CARD = {
  name: 'Dr. Tamarra R. Allen',
  firstName: 'Tamarra',
  middleName: 'R.',
  lastName: 'Allen',
  prefix: 'Dr.',
  role: 'Owner, Xenfinity LLC',
  company: 'Xenfinity LLC',
  city: 'Atlanta, GA',

  phone: '+14709712962',
  email: 'support@xenfinityai.com',
  booking: 'https://api.leadconnectorhq.com/widget/bookings/xenfinity-call',
  website: 'https://xenfinityai.com',
  linkedin: 'https://www.linkedin.com/in/tamarraallen',

  // the other side of the card
  flip: { label: 'Flip to AI Twinfluencer', href: 'influencer/index.html' },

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
    text: "Hi, I'm Dr. Tamarra, owner of Xenfinity. We set up AI so your business still answers, even when you're closed. Tap a question.",
  },
  questions: [
    {
      id: 'what',
      ask: 'What do you do?',
      audio: 'audio/what.mp3',
      text: 'We set up AI services for businesses. Replies to missed calls and texts, online booking, websites, local search, and video commercials.',
    },
    {
      id: 'help',
      ask: 'How can you help me?',
      audio: 'audio/help.mp3',
      text: "If you're too busy to sit by the phone, we set up the AI that gives your customers a reply, and a time to come in. You approve everything before it goes live.",
    },
    {
      id: 'start',
      ask: 'Where do I start?',
      audio: 'audio/start.mp3',
      text: "Save my contact first. Then tap Book a call, and pick a time. Tell me how customers reach you now, and where you're losing them.",
    },
  ],
};
