import { Section } from "./Section";

const labels = {
  student_id: "학번",
  name: "이름",
  college: "단과대학",
  department: "학과"
};

export function Info({ user }) {
  return (
    <Section title="기본 정보 (자동 입력)">
      {Object.entries(labels).map(([key, label]) => (
        <div className="info-row" key={key}>
          <span>{label}</span>
          <b>{user?.[key]}</b>
        </div>
      ))}
    </Section>
  );
}
