const { Resend } = require('resend');
const { createHmac } = require('crypto');

const resend = new Resend(process.env.RESEND_API_KEY);

// ---------- Shared guard helpers (Redis rate limits + owner alerts) ----------
const REDIS_URL = process.env.HP_KV_REST_API_URL;
const REDIS_TOKEN = process.env.HP_KV_REST_API_TOKEN;
const ALERT_TO = process.env.ALERT_EMAIL || 'hello@heartpenned.com';
let lastLocalAlert = 0;

async function redis(cmd) {
  const r = await fetch(REDIS_URL, {
    method: 'POST',
    headers: { Authorization: `Bearer ${REDIS_TOKEN}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(cmd),
  });
  const d = await r.json();
  if (d.error) throw new Error(d.error);
  return d.result;
}

async function allow(key, limit, windowSec) {
  try {
    const n = await redis(['INCR', key]);
    if (n === 1) await redis(['EXPIRE', key, windowSec]);
    return n <= limit;
  } catch (e) {
    console.error('Rate limit check failed:', e);
    alertOwner('Redis unreachable', String(e));
    return true;
  }
}

async function alertOwner(subject, detail) {
  try {
    let shouldSend = true;
    try {
      const ok = await redis(['SET', `alert:${subject}`, '1', 'EX', 3600, 'NX']);
      shouldSend = ok === 'OK';
    } catch {
      shouldSend = Date.now() - lastLocalAlert > 3600 * 1000;
    }
    if (!shouldSend) return;
    lastLocalAlert = Date.now();
    await resend.emails.send({
      from: 'HeartPenned Alerts <hello@heartpenned.com>',
      to: [ALERT_TO],
      subject: `HeartPenned alert: ${subject}`,
      text: `${subject}\n\n${detail}\n\nTime: ${new Date().toISOString()}`,
    });
  } catch (e) {
    console.error('Alert email failed:', e);
  }
}

function clientIp(req) {
  return (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
}
function today() { return new Date().toISOString().slice(0, 10); }

function escapeHtml(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
function cleanLine(s, max) {
  return String(s == null ? '' : s).replace(/[\r\n\t]+/g, ' ').trim().slice(0, max);
}
function unsubscribeUrl(email) {
  const e = email.toLowerCase();
  const t = createHmac('sha256', process.env.RESEND_API_KEY || '').update(e).digest('hex').slice(0, 32);
  return `https://heartpenned.com/api/unsubscribe?e=${encodeURIComponent(e)}&t=${t}`;
}
// ---------------------------------------------------------------------------

const PER_IP_PER_DAY = 25;        // email sends per visitor (sender copies count too)
const PER_RECIPIENT_PER_DAY = 10;  // cards to the same address
const GLOBAL_PER_DAY = 300;       // emergency brake for the whole site
const MAX_CARD_CHARS = 4000;
const HEADER_PREFIX = 'https://heartpenned.com/public/headers/';
const ELEGANT_PREFIX = 'https://heartpenned.com/public/elegant/';
const HEX = /^#[0-9A-Fa-f]{6}$/;

// Colors keyed by occasion (fallback when no themeId passed)
const occasionColors = {
  birthday:        { from: '#FF6B9D', to: '#FFB347', accent: '#FF4757' },
  anniversary:     { from: '#C9A96E', to: '#E8D5B0', accent: '#8B6914' },
  wedding:         { from: '#F8BBD9', to: '#E8D5F0', accent: '#AD5F8A' },
  sympathy:        { from: '#7B9EA6', to: '#B8D4DA', accent: '#3D6B75' },
  congratulations: { from: '#4ECDC4', to: '#95E1D3', accent: '#1A7A72' },
  thanksgiving:    { from: '#E07B39', to: '#F4A261', accent: '#8B3E0F' },
  christmas:       { from: '#2D6A4F', to: '#74C69D', accent: '#1B4332' },
  default:         { from: '#667EEA', to: '#A78BFA', accent: '#4C51BF' },
};

// Colors keyed by themeId (matches CARD_THEMES in index.html)
const themeIdColors = {
  warm:     { from: '#F5C28A', to: '#F0A060', accent: '#8B5A20' },
  blush:    { from: '#F9A8C0', to: '#F472A0', accent: '#C0446A' },
  sage:     { from: '#8BC8A0', to: '#5FAA78', accent: '#2A6A40' },
  twilight: { from: '#8890E0', to: '#6070C8', accent: '#2A3A8A' },
  gold:     { from: '#E8C84A', to: '#C8A020', accent: '#7A6010' },
  slate:    { from: '#8A9BB0', to: '#6A7A90', accent: '#3A5060' },
  dusk:     { from: '#C090D0', to: '#9060B0', accent: '#602080' },
  // Elegant designs (EL_COLORS in index.html): a thin bar in the design's line color
  'el-white': { from: '#2A4A80', to: '#2A4A80', accent: '#2A4A80' },
  'el-ivory': { from: '#B8963E', to: '#B8963E', accent: '#8A6E2A' },
  'el-blush': { from: '#C99A9E', to: '#C99A9E', accent: '#7A3E48' },
  'el-sage':  { from: '#9DB39A', to: '#9DB39A', accent: '#3F5A44' },
  'el-dusk':  { from: '#9AA3C8', to: '#9AA3C8', accent: '#3B4377' },
  'el-slate': { from: '#8C9AA8', to: '#8C9AA8', accent: '#3D4A57' },
};

function getColors(occasion, themeId) {
  if (themeId && themeIdColors[themeId]) return themeIdColors[themeId];
  if (!occasion) return occasionColors.default;
  const key = occasion.toLowerCase();
  for (const [name, colors] of Object.entries(occasionColors)) {
    if (key.includes(name)) return colors;
  }
  return occasionColors.default;
}

function buildCardEmail({ recipientName, senderName, cardText, occasion, themeId, headerImageUrl, bodyBg, frame, isSenderCopy, unsubUrl, canReply }) {
  const cardBg = bodyBg || '#ffffff';
  const colors = getColors(occasion, themeId);
  const occasionLabel = escapeHtml(occasion
    ? occasion.charAt(0).toUpperCase() + occasion.slice(1)
    : 'A Special Message');

  const paragraphs = cardText
    .split('\n')
    .filter(p => p.trim())
    .map(p => `<p style="margin:0 0 16px 0;line-height:1.8;">${escapeHtml(p.trim())}</p>`)
    .join('');

  // Build header — image if available, gradient fallback otherwise
  const headerHtml = headerImageUrl
    ? `<tr>
        <td style="border-radius:16px 16px 0 0;overflow:hidden;line-height:0;font-size:0;background-color:${cardBg};">
          <img src="${headerImageUrl}" alt="${occasionLabel}" width="560" style="width:100%;max-width:560px;height:auto;display:block;border-radius:16px 16px 0 0;" />
        </td>
      </tr>`
    : `<tr>
        <td style="background:linear-gradient(135deg,${colors.from} 0%,${colors.to} 100%);border-radius:16px 16px 0 0;padding:40px 48px 32px;text-align:center;">
          <p style="margin:0 0 8px 0;font-size:13px;letter-spacing:3px;text-transform:uppercase;color:rgba(255,255,255,0.85);">HeartPenned</p>
          <h1 style="margin:0;font-family:Georgia,serif;font-size:28px;font-weight:normal;color:#ffffff;">${occasionLabel}</h1>
        </td>
      </tr>`;

  // Elegant designs with a frame: the picture and message sit inside a thin border.
  // Corners can't be drawn in email, so they show as a single thin line.
  function framedCard() {
    const border = frame.type === 'double' ? `3px double ${frame.color}` : `1px solid ${frame.color}`;
    return `<tr>
        <td style="background-color:${cardBg};padding:12px;border-radius:16px 16px 0 0;">
          <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="100%" style="border:${border};">
            <tr><td style="line-height:0;font-size:0;"><img src="${headerImageUrl}" alt="${occasionLabel}" width="530" style="width:100%;max-width:530px;height:auto;display:block;" /></td></tr>
            <tr><td style="padding:4px 36px 32px;"><div style="font-size:17px;line-height:1.8;color:#2d2d2d;">${paragraphs}</div></td></tr>
          </table>
        </td>
      </tr>`;
  }

  // Confirmation banner shown only to sender
  const recipientDisplay = escapeHtml(recipientName || 'your recipient');
  const confirmationBanner = isSenderCopy
    ? `<tr>
        <td style="background-color:#F0F4FF;border:1px solid #D0D8F0;border-radius:10px;padding:16px 24px;margin-bottom:24px;">
          <p style="margin:0;font-family:Arial,sans-serif;font-size:13px;color:#3A4A7A;line-height:1.6;">
            <strong>Your card was sent.</strong> Below is exactly what <strong>${recipientDisplay}</strong> received.
          </p>
        </td>
      </tr>
      <tr><td style="height:24px;"></td></tr>`
    : '';

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>${occasionLabel}</title>
</head>
<body style="margin:0;padding:0;background-color:#f4f4f4;font-family:Georgia,serif;">
  <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="100%" style="background-color:#f4f4f4;">
    <tr><td style="padding:40px 20px;">
      <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="100%" style="max-width:560px;margin:0 auto;">
        ${confirmationBanner}
        ${frame && headerImageUrl ? framedCard() : `${headerHtml}
        <tr>
          <td style="background-color:${cardBg};padding:${bodyBg ? '6px' : '48px'} 48px 40px;${bodyBg ? '' : 'border-left:1px solid #e8e8e8;border-right:1px solid #e8e8e8;'}">
            <div style="font-size:17px;line-height:1.8;color:#2d2d2d;">${paragraphs}</div>
          </td>
        </tr>`}
        <tr>
          <td style="background:linear-gradient(135deg,${colors.from} 0%,${colors.to} 100%);height:6px;border-radius:0 0 16px 16px;"></td>
        </tr>
        <tr>
          <td style="padding:24px 0 0;text-align:center;">
            <p style="margin:0;font-family:Arial,sans-serif;font-size:12px;color:#999999;line-height:1.8;">
              Sent with <a href="https://heartpenned.com" style="color:${colors.accent};text-decoration:none;">HeartPenned</a>${canReply ? `<br>
              <strong style="color:#666666;">Simply reply to respond to sender.</strong>` : ''}
            </p>
            ${isSenderCopy ? `<p style="margin:10px 0 0;font-family:Arial,sans-serif;font-size:12px;color:#888888;">If HeartPenned helped, a <a href="https://ko-fi.com/heartpenned" style="color:${colors.accent};text-decoration:underline;">tip</a> helps keep the lights on. Always optional, always appreciated.</p>` : ''}
            ${unsubUrl ? `<p style="margin:8px 0 0;font-family:Arial,sans-serif;font-size:11px;color:#bbbbbb;">Don't want cards sent through HeartPenned? <a href="${unsubUrl}" style="color:#bbbbbb;text-decoration:underline;">Unsubscribe</a></p>` : ''}
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>`;
}

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = req.body || {};
  const isSenderCopy = !!body.isSenderCopy;
  const recipientEmail = cleanLine(body.recipientEmail, 254).toLowerCase();
  const recipientName  = cleanLine(body.recipientName, 80);
  const senderName     = cleanLine(body.senderName, 80);
  const senderEmail    = cleanLine(body.senderEmail, 254);
  const occasion       = cleanLine(body.occasion, 60);
  const themeId        = cleanLine(body.themeId, 30);
  const cardText       = typeof body.cardText === 'string' ? body.cardText : '';
  const headerImageUrl = typeof body.headerImageUrl === 'string'
    && (body.headerImageUrl.startsWith(HEADER_PREFIX) || body.headerImageUrl.startsWith(ELEGANT_PREFIX))
    && !body.headerImageUrl.includes('..') ? body.headerImageUrl : null;
  // Elegant designs: card color and optional frame (validated; anything else is ignored)
  const bodyBg = typeof body.bodyBg === 'string' && HEX.test(body.bodyBg) ? body.bodyBg : null;
  const frame = body.frame && ['double', 'single', 'corners'].includes(body.frame.type) && HEX.test(body.frame.color || '')
    ? { type: body.frame.type, color: body.frame.color } : null;

  if (!recipientEmail || !cardText.trim()) {
    return res.status(400).json({ error: 'Recipient email and card text are required.' });
  }
  if (cardText.length > MAX_CARD_CHARS) {
    return res.status(400).json({ error: 'This card is too long to send by email.' });
  }

  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(recipientEmail)) {
    return res.status(400).json({ error: 'Invalid email address.' });
  }

  // Respect people who unsubscribed
  try {
    if (await redis(['GET', `unsub:${recipientEmail}`])) {
      return res.status(400).json({ error: `${recipientEmail} has asked not to receive cards from HeartPenned.` });
    }
  } catch (e) { console.error('Unsubscribe check failed:', e); }

  // Rate limits
  const ip = clientIp(req);
  if (!(await allow(`rl:send:ip:${ip}:${today()}`, PER_IP_PER_DAY, 86400))) {
    return res.status(429).json({ error: "You've sent a lot of cards today! Please try again tomorrow." });
  }
  if (!isSenderCopy && !(await allow(`rl:send:to:${recipientEmail}:${today()}`, PER_RECIPIENT_PER_DAY, 86400))) {
    return res.status(429).json({ error: `${recipientEmail} has already received several cards today. Please try again tomorrow.` });
  }
  if (!(await allow(`rl:send:global:${today()}`, GLOBAL_PER_DAY, 172800))) {
    alertOwner('Daily email limit reached', `The site-wide cap of ${GLOBAL_PER_DAY} emails per day was hit.`);
    return res.status(429).json({ error: 'HeartPenned is sending a lot of cards right now. Please try again later.' });
  }

  const occasionLabel = occasion
    ? occasion.charAt(0).toUpperCase() + occasion.slice(1)
    : 'A Special Message';

  const subject = isSenderCopy
    ? `Your HeartPenned card — ${occasionLabel} 💌`
    : senderName
      ? `${senderName} sent you a ${occasionLabel} card 💌`
      : `You have a ${occasionLabel} card 💌`;

  const unsubUrl = isSenderCopy ? null : unsubscribeUrl(recipientEmail);
  const replyTo = !isSenderCopy && senderEmail && emailRegex.test(senderEmail) ? senderEmail : null;

  try {
    const { data, error } = await resend.emails.send({
      from: 'HeartPenned <hello@heartpenned.com>',
      to: [recipientEmail],
      subject,
      ...(replyTo ? { reply_to: replyTo } : {}),
      ...(unsubUrl ? { headers: { 'List-Unsubscribe': `<${unsubUrl}>` } } : {}),
      html: buildCardEmail({ recipientName, senderName, cardText, occasion, themeId, headerImageUrl, bodyBg, frame, isSenderCopy, unsubUrl, canReply: !!replyTo }),
    });
    if (error) throw new Error(error.message || JSON.stringify(error));

    return res.status(200).json({ success: true, id: data && data.id });
  } catch (error) {
    console.error('Resend error:', error);
    await alertOwner('Email sending failing', String(error && error.message || error));
    return res.status(500).json({ error: 'Failed to send email. Please try again.' });
  }
};
