<?php
// Read PHP source as text only. Optional interface-specific fields have been removed.
$regeln=json_decode($argv[1],true,512,JSON_THROW_ON_ERROR);
$domain=$argv[2];
$zahlen=['dateien'=>0,'moeglich'=>0,'domain'=>0,'woertlich'=>0];
$menge=[];
function literal($token) {
    if (count($token)!==1 || !is_array($token[0]) || $token[0][0]!==T_CONSTANT_ENCAPSED_STRING) return null;
    $s=$token[0][1];
    if (!in_array($s[0],["'",'"'],true)) return null;
    $t=substr($s,1,-1);
    // Only literal escape sequences. Complex expressions are excluded.
    if ($s[0]==="'") return strtr($t,["\\\\"=>"\\","\\'"=>"'"]);
    $map=["\\\\"=>"\\","\\\""=>'"',"\\n"=>"\n","\\t"=>"\t","\\r"=>"\r",'\\$'=>'$'];
    if (str_contains(str_replace(array_keys($map),'',$t),"\\")) return null;
    return strtr($t,$map);
}

function parameter($t,$start,$letzte,&$ende){
    $tiefe=0;
    $v=[[]];
    $i=0;
    for($k=$start,$n=count($t);$k<$n;$k++){
        $ende=$k;
        $z=$t[$k];
        if($tiefe===0 && $z===')') return $i===$letzte ? $v : null;
        if($tiefe===0 && $z===','){
            if($i===$letzte) {
                $ende=$k+1;
                return ($t[$k+1]??null)===')'?$v:null;
            }
            $v[++$i]=[];
            continue;
        }
        if(in_array($z,['(','[','{'],true)) $tiefe++;
        if(in_array($z,[')',']','}'],true)) $tiefe--;
        if($tiefe<0 || ($tiefe===0 && $z===';')) return null;
        $v[$i][]=$z;
    }
    return null;
}

while (($zeile=fgets(STDIN))!==false){
    $bytes=base64_decode(trim($zeile),true);
    if ($bytes===false) throw new Exception('Format');
    $zahlen['dateien']++;
    $t=[];
    foreach(token_get_all($bytes) as $p){
        if (is_array($p) && in_array($p[0],[T_WHITESPACE,T_COMMENT,T_DOC_COMMENT],true)) continue;
        $t[]=$p;
    }
    foreach($t as $id=>$p) {
        if (!is_array($p) || !in_array($p[0],[T_STRING,T_NAME_FULLY_QUALIFIED],true)) continue;
        $name=strtolower(ltrim($p[1],"\\"));
        if (!isset($regeln[$name]) || ($t[$id+1]??null)!=='(') continue;
        $davor=$t[$id-1]??null;
        if(is_array($davor) && in_array($davor[0],[T_FUNCTION,T_OBJECT_OPERATOR,T_NULLSAFE_OBJECT_OPERATOR,T_DOUBLE_COLON,T_NEW],true)) continue;
        $zahlen['moeglich']++;
        [$d,$x,$m]=$regeln[$name];
        $liste=parameter($t,$id+2,$d,$ende);
        if($liste===null || literal($liste[$d])!==$domain) continue;
        $zahlen['domain']++;
        $schluessel=[$x===null?'':literal($liste[$x]),literal($liste[0]),$m===null?'':literal($liste[$m])];
        if(in_array(null,$schluessel,true)||$schluessel[1]==='') continue;
        $json=json_encode($schluessel,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_UNESCAPED_LINE_TERMINATORS);
        if($json===false) continue;
        $zahlen['woertlich']++;
        $key=hash('sha256',$json);
        $menge[$key]=true;
    }
}
ksort($menge);
$ausgabe=['zahlen'=>$zahlen,'menge'=>array_keys($menge),'php'=>PHP_VERSION];
echo json_encode($ausgabe,JSON_THROW_ON_ERROR);
