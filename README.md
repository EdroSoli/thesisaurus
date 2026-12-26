# Thesisaurus

[![Tests](https://github.com/abdallahmsoliman/thesisaurus/actions/workflows/tests.yml/badge.svg)](https://github.com/abdallahmsoliman/thesisaurus/actions/workflows/tests.yml)

**For students who need a thesis and do not know where to look.**

![The first page of Thesisaurus, with a dinosaur in a graduation cap](assets/home.png)

**Status:** Online. [Try it live](https://abdallahmsoliman.github.io/thesisaurus/)

**Built with:** JavaScript, HTML, CSS, Python

**My role:** This is my own project. I had the idea, designed it, built it and tested it.

Thesis topics are hidden on many small pages. Thesisaurus digs them up and puts 297 open proposals from university groups and companies in one place, most of them in Italy. Say what you like, and the best ones come first.

## What you can do

- Search with your own words, like "robots, control, Python"
- See why a thesis fits you, and what is useful to know
- Choose universities or companies, a place, a topic, or only the paid ones
- Prepare a short email in English or Italian. You send it yourself
- Keep a list: found, sent, answered
- Find 45 more places to look
- See on which day every page was read, and hide what is taken
- Get a reminder to write again after ten days
- Use it in English or in Arabic

## Start it

[Open it online](https://abdallahmsoliman.github.io/thesisaurus/), or download the project and open `code/index.html` in your browser. You need nothing else.

![The best proposals for robots, control and Python](assets/results.png)

## Built on

This project stands on open work. Thank you to the people who made it.

- The public pages of thirteen groups and companies. Politecnico di Milano: Mechanical Systems, DEIB, the Space Propulsion Laboratory, SUPER, PoliMill, SIAMS and IC Labs. Italy: IRMA L@B in Bologna, CARI in Brescia, PIC4SeR in Turin and PRISMA Lab in Naples. Companies: Leonardo and Bosch.
- [pypdf](https://github.com/py-pdf/pypdf) (BSD licence): reads the proposals of PRISMA Lab, which are PDF files. Only the collector needs it.
- [pytest](https://github.com/pytest-dev/pytest) (MIT licence): runs the tests. The app itself uses no library.

The idea, the design and the rest of the code are mine.

## How I checked it

19 automatic tests pass. They check how the pages are read, how the topics are found, the order of the results, and the email.

To run the tests yourself:

```
cd code
pip install pytest
pytest
node --test
```

## What is missing

Thirteen sources are read automatically. All other places are only links. A topic can already be taken, so always open the page of the group. The topics and the useful skills are found by keywords, so sometimes one is wrong.

<details>
<summary><b>More details</b></summary>

### How it works

- `collect.py` reads the public pages slowly, and keeps the title, a few words, the people to ask and the link. Email addresses are never saved.
- `match.js` compares your words with every thesis. A word in the title counts more than a word in the text.
- Every card shows the day its page was read. After 45 days it says so, and a proposal with a date in the past goes away.
- Your list and your name stay in your own browser.

### Get new proposals

```
cd code
pip install pypdf
python collect.py
```

Or only one source: `python collect.py "Leonardo"`.

### Files

| Path | Contents |
|---|---|
| `code/index.html`, `code/style.css`, `code/app.js` | the page |
| `code/match.js` | the search and the email |
| `code/language.js`, `code/arabic.js` | the Arabic version |
| `code/collect.py` | collects the proposals |
| `code/data.js` | the collected proposals |
| `code/data/more.json` | more places, checked by hand |
| `code/tests/` | tests |

</details>

<div dir="rtl">

## بالعربية

مواضيع الرسائل مخفية في صفحات صغيرة كثيرة. ينقّب عنها Thesisaurus ويضعها في مكان واحد. قل ماذا تحب، والأنسب يأتي أولًا.

- ابحث بكلماتك، مثل روبوتات وتحكم وPython
- اعرف لماذا تناسبك الرسالة
- اختر جامعات أو شركات، أو مكانًا، أو المدفوعة فقط
- جهّز رسالة قصيرة بالإنجليزية أو الإيطالية
- احتفظ بقائمة بما أرسلت ومن ردّ
- اعرف متى قُرئت كل صفحة، وأخفِ ما لم يعد متاحًا
- تذكير بالكتابة مرة أخرى بعد عشرة أيام
- استخدمه بالإنجليزية أو بالعربية

</div>

## License

The code is MIT, see [LICENSE](LICENSE). The proposals belong to the groups and companies that wrote them. This is an independent student project, not a service of any university or company.

Made by [Abdallah Soliman](https://abdallahmsoliman.github.io/) · [LinkedIn](https://www.linkedin.com/in/abdallah392)
