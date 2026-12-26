import { createContext, useContext, useMemo, useState } from "react";

export type AppLanguage = "en" | "hi" | "mr";

const TRANSLATIONS: Record<AppLanguage, Record<string, string>> = {
  en: {
    "nav.home": "Home",
    "nav.questions": "Questions",
    "nav.visuals": "Visual Lab",
    "nav.concepts": "Concept Map",
    "nav.student": "Student Hub",
    "nav.teacher": "Teacher Hub",
    "nav.about": "About",
    "nav.privacy": "Privacy",
    "nav.login": "Sign in",
    "nav.logout": "Sign out",
    "nav.settings": "Settings",
    "tagline": "Find the thinking behind the answer.",
    "badge.demo": "Demo data (synthetic)",
    "badge.draft": "Draft: awaiting educator review",
    "cta.explore": "Explore Questions",
    "cta.visuals": "Open 3D Visual Lab",
    "cta.student": "Student Dashboard",
    "cta.teacher": "Teacher Dashboard",
    "voice.start": "Speak explanation",
    "voice.stop": "Stop listening",
    "voice.unavailable": "Voice input is not supported in this browser. Type your explanation instead.",
    "lang.note": "UI localized. Mathematical terms and draft items remain in English until educator translation review.",
    "student.continue": "Continue Learning",
    "student.progress": "My Progress",
    "student.journal": "Mistake Journal",
    "student.history": "Learning History",
    "student.goals": "Learning Goals",
    "teacher.classes": "Classes",
    "teacher.insights": "Class Insights",
    "teacher.assignments": "Assignments",
    "teacher.review": "Teacher Review",
    "teacher.generator": "Question Studio",
    "teacher.reports": "Reports",
  },
  hi: {
    "nav.home": "होम",
    "nav.questions": "प्रश्न",
    "nav.visuals": "विजुअल लैब",
    "nav.concepts": "कॉन्सेप्ट मैप",
    "nav.student": "छात्र डैशबोर्ड",
    "nav.teacher": "शिक्षक डैशबोर्ड",
    "nav.about": "परिचय",
    "nav.privacy": "गोपनीयता",
    "nav.login": "साइन इन",
    "nav.logout": "साइन आउट",
    "nav.settings": "सेटिंग्स",
    "tagline": "उत्तर के पीछे की सोच खोजें।",
    "badge.demo": "डेमो डेटा (सिंथेटिक)",
    "badge.draft": "ड्राफ्ट: शिक्षक समीक्षा शेष",
    "cta.explore": "प्रश्न देखें",
    "cta.visuals": "3D विजुअल लैब खोलें",
    "cta.student": "छात्र डैशबोर्ड",
    "cta.teacher": "शिक्षक डैशबोर्ड",
    "voice.start": "बोलकर समझाएं",
    "voice.stop": "सुनना बंद करें",
    "voice.unavailable": "इस ब्राउज़र में वॉइस इनपुट उपलब्ध नहीं है। कृपया लिखकर समझाएं।",
    "lang.note": "इंटरफ़ेस स्थानीयकृत है। गणितीय प्रश्न और शब्दावली शिक्षक समीक्षा तक अंग्रेज़ी में रहेंगे।",
    "student.continue": "सीखना जारी रखें",
    "student.progress": "मेरी प्रगति",
    "student.journal": "गलती डायरी",
    "student.history": "सीखने का इतिहास",
    "student.goals": "सीखने के लक्ष्य",
    "teacher.classes": "कक्षाएं",
    "teacher.insights": "कक्षा विश्लेषण",
    "teacher.assignments": "असाइनमेंट",
    "teacher.review": "शिक्षक समीक्षा",
    "teacher.generator": "प्रश्न स्टूडियो",
    "teacher.reports": "रिपोर्ट्स",
  },
  mr: {
    "nav.home": "मुख्य पृष्ठ",
    "nav.questions": "प्रश्न",
    "nav.visuals": "व्हिज्युअल लॅब",
    "nav.concepts": "संकल्पना नकाशा",
    "nav.student": "विद्यार्थी हब",
    "nav.teacher": "शिक्षक हब",
    "nav.about": "माहिती",
    "nav.privacy": "गोपनीयता",
    "nav.login": "साइन इन",
    "nav.logout": "साइन आउट",
    "nav.settings": "सेटिंग्ज",
    "tagline": "उत्तरामागचा विचार शोधा.",
    "badge.demo": "डेमो डेटा (सिंथेटिक)",
    "badge.draft": "मसुदा: शिक्षक पुनरावलोकन प्रलंबित",
    "cta.explore": "प्रश्न पहा",
    "cta.visuals": "3D व्हिज्युअल लॅब उघडा",
    "cta.student": "विद्यार्थी डॅशबोर्ड",
    "cta.teacher": "शिक्षक डॅशबोर्ड",
    "voice.start": "बोलून स्पष्ट करा",
    "voice.stop": "ऐकणे थांबवा",
    "voice.unavailable": "या ब्राउझरमध्ये व्हॉइस इनपुट उपलब्ध नाही. कृपया टाइप करून स्पष्ट करा.",
    "lang.note": "इंटरफेस भाषांतरित आहे. गणितीय प्रश्न आणि संज्ञा शिक्षक पुनरावलोकनापर्यंत इंग्रजीत राहतील.",
    "student.continue": "शिकणे सुरू ठेवा",
    "student.progress": "माझी प्रगती",
    "student.journal": "चुकांची वही",
    "student.history": "अध्ययन इतिहास",
    "student.goals": "शिकण्याची उद्दिष्टे",
    "teacher.classes": "वर्ग",
    "teacher.insights": "वर्ग विश्लेषण",
    "teacher.assignments": "असाइनमेंट्स",
    "teacher.review": "शिक्षक आढावा",
    "teacher.generator": "प्रश्न स्टुडिओ",
    "teacher.reports": "अहवाल",
  },
};

interface I18nValue {
  language: AppLanguage;
  setLanguage: (lang: AppLanguage) => void;
  t: (key: string) => string;
}

const I18nContext = createContext<I18nValue>({
  language: "en",
  setLanguage: () => undefined,
  t: (k) => k,
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguage] = useState<AppLanguage>("en");
  const value = useMemo<I18nValue>(
    () => ({
      language,
      setLanguage,
      t: (key: string) => TRANSLATIONS[language][key] ?? TRANSLATIONS.en[key] ?? key,
    }),
    [language]
  );
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  return useContext(I18nContext);
}
