// MaxMusic (MeeTube's music side, "MeeTune") settings the panel can set. Each lives in the app's
// SharedPreferences file "meetune"; the key's prefix tells the app the type:
//   mmb_ boolean, mmi_ int, mmf_ float, mms_ text, mm_eq = Equalizer (special: -1 off, 0..12 preset).
// The part after the prefix is MeeTune's own preference name. Defaults = MeeTune's own defaults.
const ONOFF = [[true, "চালু"], [false, "বন্ধ"]];
const QUALITY = [[0, "High (সবচেয়ে ভালো শব্দ)"], [1, "Normal"], [2, "Low (কম ডেটা)"]];

export const MM_GROUPS = [
  {
    t: "চেহারা",
    items: [
      { k: "mmi_player_style", def: 0, t: "প্লেয়ারের স্টাইল", d: "গান চলার সময় প্লেয়ার দেখতে কেমন হবে।",
        o: [[0, "MaxMusic Glass (ডিফল্ট)"], [1, "Glacier (বড় বাটন, ঢেউ খেলানো বার)"], [2, "Glastic Glacier (কাচের Glacier)"]] },
      { k: "mmb_brand_name", def: true, t: "Home-এ লোগোর পাশে নাম", d: "বন্ধ করলে MaxMusic-এর Home-এ শুধু লোগো (আইকন) দেখাবে, নাম লেখা থাকবে না।", o: [[true, "নাম + লোগো"], [false, "শুধু লোগো"]] },
      { k: "mms_brand_label", def: "", text: 15, t: "লোগোর পাশের নাম", d: "খালি রাখলে \"MaxMusic\" দেখাবে। সর্বোচ্চ ১৫ অক্ষর।" },
      { k: "mmb_cover_glow", def: true, t: "কভারের পেছনের আলো", d: "গানের ছবির পেছনে নরম আলো। বন্ধ করলে স্ক্রল একটু বেশি মসৃণ।", o: ONOFF },
      { k: "mmb_ambient", def: true, t: "Ambient blur", d: "প্লেয়ারের পেছনে গানের ছবির ঝাপসা রং।", o: ONOFF },
      { k: "mmi_ambient_speed", def: 2, t: "Ambient কত দ্রুত বদলাবে", d: "গানের ভিডিও থাকলে পেছনের রং কত তাড়াতাড়ি বদলাবে।",
        o: [[0, "সাথে সাথে"], [1, "দ্রুত"], [2, "স্বাভাবিক"], [3, "ধীরে"]] },
      { k: "mmb_beat_pulse", def: false, t: "বিটের সাথে কাঁপা (Beat pulse)", d: "ভিডিও ছাড়া গানে পেছনের রং বেসের তালে তালে কাঁপবে।", o: ONOFF },
      { k: "mmi_pulse_strength", def: 0, t: "Beat pulse কতটা জোরে", d: "", o: [[0, "হালকা"], [1, "মাঝারি"], [2, "জোরে"]] },
      { k: "mmb_speed_dial", def: false, t: "Home-এ Speed dial", d: "\"Listen again\" অংশ ৩×৩ বর্গাকার টাইলে দেখাবে।", o: ONOFF },
      { k: "mmi_widget_glass", def: 63, t: "Widget-এর কাচ", d: "হোম স্ক্রিনের MaxMusic widget কতটা স্বচ্ছ হবে।",
        o: [[0, "পুরো স্বচ্ছ"], [25, "২৫%"], [50, "৫০%"], [63, "৬৩% (ডিফল্ট)"], [80, "৮০%"], [100, "পুরো ভরা"]] },
    ],
  },
  {
    t: "প্লেয়ার",
    items: [
      { k: "mmi_play_mode", def: 2, t: "গান শেষ হলে", d: "একটা গান শেষ হলে কী হবে।",
        o: [[2, "পরের গান (Autoplay)"], [4, "এলোমেলো (Shuffle)"], [3, "একই গান আবার"], [0, "থেমে যাবে"]] },
      { k: "mmb_player_volume", def: true, t: "ভলিউম স্লাইডার", d: "প্লেয়ারে ভলিউম বার।", o: ONOFF },
      { k: "mmb_player_format", def: true, t: "শব্দের মানের লেবেল", d: "ভলিউমের নিচে অডিও কোয়ালিটি দেখাবে।", o: ONOFF },
      { k: "mmb_best_part", def: true, t: "Best part", d: "গানের সেরা অংশে যাওয়ার পিল।", o: ONOFF },
      { k: "mmb_mini_like", def: true, t: "ছোট প্লেয়ারে লাইক", d: "নিচের ছোট প্লেয়ারে Pause-এর পাশে হার্ট।", o: ONOFF },
      { k: "mmb_player_comments", def: true, t: "কমেন্ট", d: "প্লেয়ারের More মেনুতে কমেন্ট।", o: ONOFF },
      { k: "mmb_player_button_mode", def: true, t: "প্লেয়ারের নিচে: Mode", d: "", o: ONOFF },
      { k: "mmb_player_button_lyrics", def: true, t: "প্লেয়ারের নিচে: Lyrics", d: "", o: ONOFF },
      { k: "mmb_player_button_cast", def: true, t: "প্লেয়ারের নিচে: Cast", d: "", o: ONOFF },
      { k: "mmb_player_button_queue", def: true, t: "প্লেয়ারের নিচে: Queue", d: "", o: ONOFF },
      { k: "mmb_player_button_comments", def: true, t: "প্লেয়ারের নিচে: Comments", d: "", o: ONOFF },
      { k: "mmf_speed", def: 1, t: "গানের গতি", d: "গান কত গতিতে বাজবে। ভিডিওর গতি এতে বদলায় না।",
        o: [[0.75, "০.৭৫×"], [0.9, "০.৯×"], [1, "স্বাভাবিক (১×)"], [1.1, "১.১×"], [1.25, "১.২৫×"], [1.5, "১.৫×"]] },
      { k: "mmf_volume", def: 1, t: "গানের ভলিউম", d: "১০০%-এর বেশি = ভলিউম বুস্ট।",
        o: [[0.5, "৫০%"], [0.75, "৭৫%"], [1, "১০০% (স্বাভাবিক)"], [1.25, "১২৫%"], [1.5, "১৫০%"], [2, "২০০%"]] },
    ],
  },
  {
    t: "শব্দ",
    items: [
      { k: "mm_eq", def: -1, t: "Equalizer", d: "বন্ধ, অথবা একটা তৈরি করা সেটিং। শুধু MaxMusic-এর গানে, ভিডিওর শব্দ যেমন আছে তেমন থাকবে।",
        o: [[-1, "বন্ধ"], [0, "Flat"], [1, "Bass boost"], [2, "Bass reducer"], [3, "Treble boost"], [4, "Vocal"], [5, "Rock"], [6, "Pop"],
          [7, "Jazz"], [8, "Classical"], [9, "Electronic"], [10, "Hip hop"], [11, "Acoustic"], [12, "Loudness"]] },
      { k: "mmi_spatial", def: 4, t: "Spatial audio", d: "হেডফোনে শব্দ কতটা চওড়া শোনাবে।",
        o: [[0, "বন্ধ"], [1, "Light"], [2, "Strong"], [3, "Cinema"], [4, "Wide (ডিফল্ট)"]] },
      { k: "mmb_head_tracking", def: false, t: "Head tracking", d: "মাথা ঘোরালে শব্দের দিক বদলাবে (সাপোর্ট করা হেডফোনে)।", o: ONOFF },
      { k: "mmb_loudness", def: true, t: "সব গান সমান জোরে", d: "YouTube-এর হিসাবে সব গান এক রকম জোরে বাজবে।", o: ONOFF },
      { k: "mmi_crossfade_s", def: 0, t: "Crossfade", d: "এক গান শেষ হতে হতে পরেরটা শুরু।",
        o: [[0, "বন্ধ (ফাঁক ছাড়া)"], [2, "২ সেকেন্ড"], [4, "৪ সেকেন্ড"], [6, "৬ সেকেন্ড"], [8, "৮ সেকেন্ড"], [10, "১০ সেকেন্ড"], [12, "১২ সেকেন্ড"]] },
      { k: "mmb_automix", def: false, t: "MaxMusic Mix (Beta)", d: "তালে তালে মিলিয়ে এক গান থেকে আরেক গানে যাবে।", o: ONOFF },
      { k: "mmb_smooth_switch", def: true, t: "মসৃণভাবে গান বদল", d: "হাতে গান বদলালে আগেরটা আস্তে কমে, নতুনটা আস্তে বাড়ে।", o: ONOFF },
      { k: "mmb_bit_perfect", def: false, t: "Bit-perfect (USB DAC)", d: "সাপোর্ট করা USB DAC-এ আসল মানে শব্দ।", o: ONOFF },
      { k: "mmb_slowed_on", def: false, t: "Slowed + Reverb", d: "গান ধীর আর গমগমে শোনাবে।", o: ONOFF },
    ],
  },
  {
    t: "গানের মান ও ডাউনলোড",
    items: [
      { k: "mmi_stream_quality", def: 0, t: "Wi-Fi-তে গানের মান", d: "", o: QUALITY },
      { k: "mmi_stream_quality_mobile", def: 0, t: "মোবাইল ডেটায় গানের মান", d: "", o: QUALITY },
      { k: "mmi_download_quality", def: 0, t: "ডাউনলোডের মান", d: "", o: [[0, "High (AAC ১২৮ kbps)"], [-2, "Low (AAC ৪৮ kbps)"]] },
      { k: "mmb_download_lyrics", def: true, t: "ডাউনলোডের সাথে লিরিক্স", d: "নেট ছাড়াও লিরিক্স দেখাবে।", o: ONOFF },
    ],
  },
  {
    t: "লিরিক্স, Canvas ও ইতিহাস",
    items: [
      { k: "mmb_word_lyrics", def: true, t: "শব্দে শব্দে লিরিক্স", d: "বন্ধ করলে লাইন ধরে ধরে।", o: ONOFF },
      { k: "mmb_lyrics_hint", def: true, t: "\"Lyrics available\" ইঙ্গিত", d: "", o: ONOFF },
      { k: "mmb_canvas_covers", def: true, t: "Canvas (চলমান কভার)", d: "গানের কভারের জায়গায় ছোট চলমান ভিডিও।", o: ONOFF },
      { k: "mmb_canvas_video", def: true, t: "মিউজিক ভিডিও থেকে লুপ", d: "", o: ONOFF },
      { k: "mmb_canvas_spotify", def: false, t: "আগে Spotify-র Canvas", d: "", o: ONOFF },
      { k: "mmb_canvas_mobile", def: false, t: "মোবাইল ডেটায় লুপ", d: "বন্ধ = শুধু Wi-Fi-তে।", o: ONOFF },
      { k: "mmb_canvas_light", def: false, t: "হালকা লুপ", d: "অর্ধেক ডেটা লাগে (480p থেকে)।", o: ONOFF },
      { k: "mmb_history_sync", def: true, t: "ইতিহাস YouTube Music-এর সাথে", d: "সাইন ইন করা থাকলে শোনা গানের ইতিহাস অ্যাকাউন্টের সাথে মিলবে।", o: ONOFF },
    ],
  },
];

export const MM_ITEMS = MM_GROUPS.flatMap((g) => g.items);

export function mmRule(item) {
  if (item.text) return (v) => typeof v === "string" && v.length <= item.text && !/[\u0000-\u001f]/.test(v);
  return (v) => item.o.some((o) => o[0] === v);
}
