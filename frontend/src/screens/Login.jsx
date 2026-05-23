import { School } from "lucide-react";

export function Login({ onLogin }) {
  return (
    <div className="login">
      <div className="logo">
        <School size={34} />
      </div>
      <h2>SKKU:SNS</h2>
      <p>태그 기반 개인화 통합 공지 서비스</p>
      <button className="primary" onClick={onLogin}>시작하기</button>
      <small>로컬 개발 계정으로 개인화 공지 기능을 사용합니다.</small>
    </div>
  );
}
