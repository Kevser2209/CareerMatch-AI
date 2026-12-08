import { ScoreRing } from './ScoreRing'
import { ChipList, LearningCards, TextList } from './InsightList'
import { formatScore } from '../utils/format'
import { buttonClass } from '../utils/styles'

export function MatchView({ result, onReport, reportNote }) {
  const analysis = result.analysis ?? result
  const semanticKnown = Object.prototype.hasOwnProperty.call(result, 'semantic_similarity')
  const semantic = semanticKnown ? result.semantic_similarity : undefined

  return (
    <div className="space-y-4">
      <section className="surface p-4">
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <ScoreRing value={analysis.overall_score} label="Genel örtüşme" note="İşe alım olasılığı değildir" color="#FF783E" />
          <ScoreRing value={analysis.textual_similarity} label="TF-IDF benzerliği" note="Metin örtüşmesi" color="#3B82F6" />
          <ScoreRing
            value={analysis.skill_match_score}
            label="Yetenek kapsamı"
            note={analysis.skill_match_score === null ? 'İlanda katalog kapsamında teknik yetenek tespit edilemedi.' : 'Eşleşen / tespit edilen'}
            color="#10B981"
          />
          <ScoreRing
            value={semantic === undefined ? null : semantic}
            label="Anlamsal benzerlik"
            note={semantic == null ? 'Ayrı metrik. Genel skora eklenmez.' : result.similarity_method || 'Yerel model'}
            color="#EC4899"
          />
        </div>
        <p className="mt-4 text-sm muted">
          Genel skor, beceri kapsamının %70’i ile TF-IDF metin benzerliğinin %30’udur. Kapsam yoksa yalnızca metin benzerliği kullanılır. Anlamsal skor bu formülün dışındadır.
        </p>
        {semantic === null && result.semantic_warning ? <p className="mt-2 text-sm">{result.semantic_warning}</p> : null}
        {semantic === undefined ? <p className="mt-2 text-sm muted">Bu kayıt anlamsal skor içermiyor.</p> : null}
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Eşleşen yetenekler</h2>
          <ChipList items={analysis.matched_skills} empty="Eşleşen katalog yeteneği yok." />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">CV'de tespit edilemeyen yetenekler</h2>
          <ChipList items={analysis.missing_skills} empty="Bu başlıkta tespit edilemeyen katalog yeteneği yok." />
          <p className="mt-3 text-xs muted">Tespit edilemeyen bir yetenek, adayda olmadığı anlamına gelmez.</p>
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Özgeçmişte olup ilanda görünmeyenler</h2>
          <ChipList items={analysis.additional_skills} empty="Ek katalog yeteneği yok." />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Zorunlu ve tercih edilen</h2>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide muted">Zorunlu</p>
          <ChipList items={result.required_skills} empty="İlanda zorunlu diye işaretlenen katalog yeteneği yok." />
          <p className="mb-2 mt-3 text-xs font-semibold uppercase tracking-wide muted">Tercih</p>
          <ChipList items={result.preferred_skills} empty="Tercih diliyle işaretlenen katalog yeteneği yok." />
        </article>
      </section>

      <section className="grid gap-4 lg:grid-cols-3">
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Deneyim ifadeleri</h2>
          <TextList items={result.experience_requirements} empty="İlanda açık deneyim ifadesi bulunamadı." />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Eğitim ifadeleri</h2>
          <TextList items={result.education_requirements} empty="İlanda açık eğitim ifadesi bulunamadı." />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Sertifika ifadeleri</h2>
          <TextList items={result.certification_requirements} empty="İlanda açık sertifika ifadesi bulunamadı." />
        </article>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Eşleşen zorunlu gereksinimler</h2>
          <ChipList items={result.matched_requirements} empty="Özgeçmişte karşılığı görülen zorunlu yetenek yok." />
          <h3 className="mb-2 mt-4 text-sm font-semibold">CV'de görülmeyen zorunlu gereksinimler</h3>
          <ChipList items={result.undetected_requirements} empty="Bu listede kayıt yok." />
          <h3 className="mb-2 mt-4 text-sm font-semibold">Belirsiz gereksinimler</h3>
          <ChipList items={result.uncertain_requirements} empty="Belirsiz diye ayrılan yetenek yok." />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 text-base font-semibold">Öğrenme planı</h2>
          <LearningCards items={result.learning_plan} />
        </article>
      </section>

      <section className="surface p-4">
        <h2 className="mb-3 text-base font-semibold">Yöntem notları</h2>
        <TextList items={[...(analysis.warnings ?? []), ...(result.method_notes ?? [])]} empty="Yöntem notu yok." />
        <h3 className="mb-2 mt-4 text-sm font-semibold">Öneriler</h3>
        <TextList items={analysis.recommendations} empty="Öneri üretilmedi." />
        {onReport ? (
          <div className="mt-4">
            <button type="button" className={buttonClass('secondary')} onClick={onReport}>PDF rapor indir</button>
            {reportNote ? <p className="mt-2 text-xs muted">{reportNote}</p> : null}
          </div>
        ) : null}
        <p className="mt-3 text-xs muted">Şirket: {analysis.company || '—'} · Pozisyon: {analysis.position || '—'} · Genel skor {formatScore(analysis.overall_score)}</p>
      </section>
    </div>
  )
}
